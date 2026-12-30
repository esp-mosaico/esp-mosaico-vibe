/* SPDX-License-Identifier: MIT. PUBLIC CONTRACT TEST DOUBLE, not official GSP.
 *
 * TEMPLATE for a GSP producer contract test. To reuse: replace the app_* / stage_*
 * calls with your app's, keep the three ideas --
 *   1. a producer thread + a band thread + this (render) thread, with random jitter;
 *   2. every committed frame compared with a synchronous prepare of the same views, in order,
 *      and the panel (painted by draw callbacks) compared with the frame;
 *   3. the pages of the displayed plane mprotect'ed read-only from start() until finished()
 *      reports the build done, so a build that writes what the draws read dies with SIGBUS
 *      (ThreadSanitizer on macOS did not catch such races; this does, deterministically).
 * Register it in CMake with Threads::Threads and run it under ctest.
 *
 * Frames built on a producer thread while this thread ticks and draws. Every
 * committed frame must equal a synchronous app_stage_prepare of the same views
 * in the same order, and the panel must equal the frame. The stage also splits
 * its bands onto a third thread. While a build runs on the producer, the pages
 * of the displayed plane are read-only: a build that writes what the draws read
 * faults instead of passing by luck. */
#include "app_gsp_app.h"
#include "app_play_host.h"
#include <assert.h>
#include <errno.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>
struct mock_gsp {esp_gsp_canvas_draw_cb_t draw;void*dc;esp_gsp_timer_cb_t tick;void*tc;uint32_t tick_ms;esp_gsp_pointer_observer_cb_t pointer;void*pc;app_damage_t requests;unsigned calls,partials;};
static uint64_t now;static uint64_t clk(void*p){(void)p;return now;}
esp_gsp_err_t esp_gsp_canvas_set_draw_cb(esp_gsp_handle_t u,uint16_t b,esp_gsp_canvas_draw_cb_t cb,void*c){(void)b;u->draw=cb;u->dc=c;app_damage_all(&u->requests);return 0;}
esp_gsp_err_t esp_gsp_canvas_invalidate_dirty(esp_gsp_handle_t u,uint16_t b,gsp_rect_t r){(void)b;assert(r.x1>=0&&r.y1>=0&&r.x2<=480&&r.y2<=480&&r.x2>r.x1&&r.y2>r.y1);u->calls++;if((r.x2-r.x1)*(r.y2-r.y1)<480*480)u->partials++;app_damage_add(&u->requests,(app_rect_t){r.x1,r.y1,r.x2-r.x1,r.y2-r.y1},0);return 0;}
esp_gsp_err_t esp_gsp_canvas_stop(esp_gsp_handle_t u,uint16_t b){(void)b;u->draw=NULL;return 0;}
esp_gsp_err_t esp_gsp_flush(esp_gsp_handle_t u,uint32_t t){(void)u;(void)t;return 0;}
void*esp_gsp_timer_create(esp_gsp_handle_t u,uint32_t ms,esp_gsp_timer_cb_t cb,void*c){assert(ms>=8);u->tick=cb;u->tc=c;u->tick_ms=ms;return u;}
esp_gsp_err_t esp_gsp_timer_delete(esp_gsp_handle_t u,void*t){assert(t==u);u->tick=NULL;return 0;}
esp_gsp_err_t esp_gsp_set_pointer_observer(esp_gsp_handle_t u,esp_gsp_pointer_observer_cb_t cb,void*c){u->pointer=cb;u->pc=c;return 0;}
static unsigned paint(struct mock_gsp*u,uint16_t*display){app_rect_t rs[32];size_t n=app_damage_rects(&u->requests,rs,32);unsigned calls=0;for(size_t j=0;j<n;j++){app_rect_t r=rs[j];for(int yy=r.y;yy<r.y+r.h;yy+=17){int h=r.y+r.h-yy;if(h>17)h=17;esp_gsp_canvas_surface_t s={.pixels=display+yy*480+r.x,.x=r.x,.y=yy,.width=(uint16_t)r.w,.height=(uint16_t)h,.stride_bytes=960,.pixel_format=ESP_GSP_CANVAS_PIXEL_RGB565};u->draw(&s,u->dc);calls++;}}app_damage_clear(&u->requests);return calls;}

static unsigned rnd_state=12345;static unsigned rnd(unsigned n){rnd_state=rnd_state*1103515245u+12345u;return (rnd_state>>16)%n;}
static void pause_us(unsigned us){struct timespec t={0,(long)us*1000};nanosleep(&t,NULL);}

/* The whole pages inside the stage's displayed plane. */
static void*guard_lo;static size_t guard_len;static unsigned guarded_builds;
static void guard_init(const uint16_t*pixels){
 const uintptr_t pg=(uintptr_t)sysconf(_SC_PAGESIZE),a=((uintptr_t)pixels+pg-1)&~(pg-1),b=((uintptr_t)pixels+480*480*2)&~(pg-1);
 assert(b>a+pg*8);guard_lo=(void*)a;guard_len=(size_t)(b-a);
}
static void guard(bool on){assert(!mprotect(guard_lo,guard_len,on?PROT_READ:PROT_READ|PROT_WRITE));}
/* The producer thread: one job at a time, reported once. Views are recorded in
 * start order -- including the ones refused and built inline -- because that is
 * the order the adapter commits them in. */
static struct {
 pthread_mutex_t mu;pthread_cond_t cv;
 app_gsp_job_fn fn;void*arg;bool queued,running,done,quit,hold;int refuse_percent;
 app_app_view_t views[8];unsigned recorded,replayed;unsigned started,refused;
} P={PTHREAD_MUTEX_INITIALIZER,PTHREAD_COND_INITIALIZER};
static void*producer_thread(void*unused){
 (void)unused;unsigned seed=777;pthread_mutex_lock(&P.mu);
 for(;;){
  while(!P.quit&&(!P.queued||P.hold))pthread_cond_wait(&P.cv,&P.mu);
  if(P.quit)break;
  app_gsp_job_fn fn=P.fn;void*arg=P.arg;P.queued=false;P.running=true;
  pthread_mutex_unlock(&P.mu);
  seed=seed*1103515245u+12345u;pause_us((seed>>16)%1500);
  fn(arg);
  pthread_mutex_lock(&P.mu);P.running=false;P.done=true;pthread_cond_broadcast(&P.cv);
 }
 pthread_mutex_unlock(&P.mu);return NULL;
}
static bool p_start(void*user,app_gsp_job_fn fn,void*arg){
 (void)user;const app_gsp_app_t*v=arg;pthread_mutex_lock(&P.mu);
 assert(!P.queued&&!P.running&&!P.done); /* never a second build before the first is collected */
 assert(P.recorded-P.replayed<8);P.views[P.recorded++%8]=v->building;
 if((int)rnd(100)<P.refuse_percent){P.refused++;pthread_mutex_unlock(&P.mu);return false;}
 guard(true);guarded_builds++;
 P.fn=fn;P.arg=arg;P.queued=true;P.started++;pthread_cond_broadcast(&P.cv);pthread_mutex_unlock(&P.mu);return true;
}
static bool p_finished(void*user,uint32_t ms){
 (void)user;pthread_mutex_lock(&P.mu);
 if(!P.done&&ms){struct timespec t;clock_gettime(CLOCK_REALTIME,&t);t.tv_nsec+=(long)ms*1000000L;t.tv_sec+=t.tv_nsec/1000000000L;t.tv_nsec%=1000000000L;
  while(!P.done){if(pthread_cond_timedwait(&P.cv,&P.mu,&t)==ETIMEDOUT)break;}}
 bool d=P.done;P.done=false;if(d)guard(false); /* the commit comes next */
 pthread_mutex_unlock(&P.mu);return d;
}
static bool producer_idle(void){pthread_mutex_lock(&P.mu);bool idle=!P.queued&&!P.running;pthread_mutex_unlock(&P.mu);return idle;}
static bool producer_running(void){pthread_mutex_lock(&P.mu);bool r=P.running;pthread_mutex_unlock(&P.mu);return r;}
static void wait_producer_idle(void){pthread_mutex_lock(&P.mu);while(P.queued||P.running)pthread_cond_wait(&P.cv,&P.mu);pthread_mutex_unlock(&P.mu);}

/* Two-core bands on a third thread, as on the board. */
static struct {pthread_mutex_t mu;pthread_cond_t cv;app_stage_band_fn fn;void*arg;bool go,done,quit;} B={PTHREAD_MUTEX_INITIALIZER,PTHREAD_COND_INITIALIZER};
static void*band_thread(void*unused){
 (void)unused;pthread_mutex_lock(&B.mu);
 for(;;){while(!B.quit&&!B.go)pthread_cond_wait(&B.cv,&B.mu);if(B.quit)break;B.go=false;
  app_stage_band_fn fn=B.fn;void*arg=B.arg;pthread_mutex_unlock(&B.mu);fn(arg,1);
  pthread_mutex_lock(&B.mu);B.done=true;pthread_cond_broadcast(&B.cv);}
 pthread_mutex_unlock(&B.mu);return NULL;
}
static void band_dispatch(void*user,app_stage_band_fn fn,void*arg,int n){
 (void)user;(void)n;pthread_mutex_lock(&B.mu);B.fn=fn;B.arg=arg;B.done=false;B.go=true;pthread_cond_broadcast(&B.cv);pthread_mutex_unlock(&B.mu);
 fn(arg,0);
 pthread_mutex_lock(&B.mu);while(!B.done)pthread_cond_wait(&B.cv,&B.mu);pthread_mutex_unlock(&B.mu);
}

static void replay(app_stage_t*ref,const app_gsp_app_t*v){
 pthread_mutex_lock(&P.mu);
 while(P.replayed<v->frames){app_app_view_t view=P.views[P.replayed++%8];pthread_mutex_unlock(&P.mu);assert(app_stage_prepare(ref,&view,false));pthread_mutex_lock(&P.mu);}
 pthread_mutex_unlock(&P.mu);
}
int main(int argc,char**argv){
 assert(argc==2);void*h=app_play_host_open(argv[1]),*hr=app_play_host_open(argv[1]);assert(h&&hr);
 app_app_t*a=app_play_host_app(h);app_stage_t*s=app_play_host_stage(h),*ref=app_play_host_stage(hr);
 void*ctx1_memory=malloc(app_actor_ctx_size());app_actor_ctx_t*ctx1=app_actor_ctx_init(ctx1_memory,app_actor_ctx_size());assert(ctx1);
 app_stage_set_parallel(s,band_dispatch,NULL,ctx1);
 pthread_t pt,bt;assert(!pthread_create(&pt,NULL,producer_thread,NULL));assert(!pthread_create(&bt,NULL,band_thread,NULL));
 app_gsp_producer_t prod={p_start,p_finished,NULL,8};
 app_gsp_app_t v={0};struct mock_gsp u={0};
 {app_gsp_producer_t bad=prod;bad.poll_ms=40;assert(app_gsp_app_start_producer(&v,&u,1,a,s,clk,NULL,33,&bad)==ESP_GSP_ERR_INVALID_ARG);bad=prod;bad.finished=NULL;assert(app_gsp_app_start_producer(&v,&u,1,a,s,clk,NULL,33,&bad)==ESP_GSP_ERR_INVALID_ARG);}
 app_app_view_t first;assert(app_app_view(a,&first));assert(app_stage_prepare(ref,&first,true));
 assert(!app_gsp_app_start_producer(&v,&u,1,a,s,clk,NULL,33,&prod));assert(u.tick_ms==8);
 assert(!memcmp(app_stage_pixels(s),app_stage_pixels(ref),480*480*2));guard_init(app_stage_pixels(s));
 uint16_t*display=calloc(480*480,2);assert(display);
 app_motion_command_t ball={.kind=APP_CMD_ACTION};strcpy(ball.action,"ball");assert(app_gsp_app_post(&v,&ball));
 unsigned compared=0,overlapping_draws=0,callbacks=0,busy_ticks=0,unblocked_ticks=0;bool down=false;int held=0;
 for(int i=0;i<1400;i++){
  P.refuse_percent=(i/200)%2?15:0;
  v.producer.wait_ms=(i/350)%2?3:0; /* ticks that block in finished() for a moment */
  /* Scripted input: taps on the body, a drag that bends it, the menu (opened by
   * the toolbar tap) and its close, expressions. */
  if(i==150||i==420||i==900){u.pointer(&u,240,250,true,u.pc);down=true;held=0;}
  if(down&&++held>6&&!(i>=420&&i<520)){u.pointer(&u,240,250,false,u.pc);down=false;}
  if(down&&i>=420&&i<520)u.pointer(&u,240+(i-420)*1,250-(i-420)/3,true,u.pc);
  if(i==520&&down){u.pointer(&u,340,217,false,u.pc);down=false;}
  if(i==650){u.pointer(&u,375,449,true,u.pc);}if(i==653)u.pointer(&u,375,449,false,u.pc);
  if(i==760){app_motion_command_t c={.kind=APP_CMD_ACTION};strcpy(c.action,"close_menu");assert(app_gsp_app_post(&v,&c));}
  if(i%97==0)assert(app_gsp_app_post(&v,&(app_motion_command_t){.kind=APP_CMD_EXPRESSION,.a=(int)(i/97)%5}));
  now+=8000;u.tick(&u,u.tc);assert(v.errors==0);
  if(v.build_busy)busy_ticks++;else if(v.producer.wait_ms)unblocked_ticks++;
  replay(ref,&v);
  if(P.replayed==v.frames){assert(!memcmp(app_stage_pixels(s),app_stage_pixels(ref),480*480*2));compared++;}
  bool overlap=producer_running();
  callbacks+=paint(&u,display);
  assert(!memcmp(display,app_stage_pixels(s),480*480*2));
  if(overlap)overlapping_draws++;
  /* Let virtual time run ahead of a slow build sometimes, never by much. */
  if(v.build_busy&&rnd(4)==0)wait_producer_idle();
  if(rnd(8)==0)pause_us(rnd(800));
 }
 assert(v.frames>100&&compared>100&&overlapping_draws>10&&P.refused>0&&busy_ticks>0&&unblocked_ticks>0);
 v.producer.wait_ms=0;
 /* Stop with a build that cannot finish: time out, keep everything, then succeed. */
 P.refuse_percent=0;pthread_mutex_lock(&P.mu);P.hold=true;while(P.running)pthread_cond_wait(&P.cv,&P.mu);pthread_mutex_unlock(&P.mu);
 /* Tick until a build is started that the held producer cannot run. */
 bool held_build=false;
 for(int i=0;i<40&&!held_build;i++){now+=8000;u.tick(&u,u.tc);pthread_mutex_lock(&P.mu);held_build=v.build_busy&&P.queued;pthread_mutex_unlock(&P.mu);}
 assert(held_build);
 assert(app_gsp_app_stop(&v,20)==ESP_GSP_ERR_TIMEOUT);assert(v.live&&v.app==a&&v.stage==s&&!u.tick);
 pthread_mutex_lock(&P.mu);P.hold=false;pthread_cond_broadcast(&P.cv);pthread_mutex_unlock(&P.mu);
 assert(app_gsp_app_stop(&v,5000)==0);assert(!v.live&&!v.build_busy&&producer_idle());
 pthread_mutex_lock(&P.mu);P.quit=true;pthread_cond_broadcast(&P.cv);pthread_mutex_unlock(&P.mu);
 pthread_mutex_lock(&B.mu);B.quit=true;pthread_cond_broadcast(&B.cv);pthread_mutex_unlock(&B.mu);
 pthread_join(pt,NULL);pthread_join(bt,NULL);
 printf("{\"suite\":\"gsp_producer_contract_double\",\"pass\":true,\"frames\":%u,\"compared\":%u,\"overlapping_draws\":%u,\"refused\":%u,\"started\":%u,\"busy_ticks\":%u,\"callbacks\":%u,\"guarded_builds\":%u,\"pixel_difference\":0}\n",
  v.frames,compared,overlapping_draws,P.refused,P.started,busy_ticks,callbacks,guarded_builds);
 free(display);free(ctx1_memory);app_play_host_close(h);app_play_host_close(hr);return 0;
}
