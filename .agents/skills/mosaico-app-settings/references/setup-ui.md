# Phone and device setup reference

Apply this to the selected product's real capabilities. Label proposed screens
in the design brief. Check that a user can finish with the tools they have.

## Standard page and application responsibilities

Use the selected Utils component's standard page when supported. Show
**应用与设备设置 / App & device settings** above the verified device ID.
Name the current app inside its card so users can tell who receives their data.
Keep Wi-Fi and system language distinct from the app fields and page language.

- Provide public profile text, ordinary and masked fields, app-specific rules,
  edit effects, removal wording and an encoder matching the firmware parser.
  No saved values, keys, session data or account IDs belong in a profile.
- Keep validation, confirmation, storage, network trials and activation on the
  device. A pending edit or an IP address never proves successful persistence.
- Render the same page for preview and firmware. Test both languages, optional
  controls, blank-field preservation, rejected edits, cancel, expiry, removal,
  and the final device result. Check a second field set when changing the
  shared renderer. If Utils is unavailable, document the design and mark
  rendering or transport support unverified.

## Example handoff

| Step | Phone or trusted client | Device |
| --- | --- | --- |
| Start | Open the app's documented enrollment entry | Settings → Scan to configure. Show LAN or hotspot and its SSID. Show device identity and whether an account is linked. Offer offline use. |
| Pair | Confirm the matching device. For a temporary hotspot, stay connected despite the no-internet prompt and use the displayed local address if the portal does not open. | Show a fresh QR, manual fallback, remaining time and Cancel. Expire on exit. Never encode an application key in the QR. |
| Edit | Lead with application fields. Group device settings separately. On trusted LANs require protected submissions for keys and passwords. No plaintext fallback. Explain which blanks keep existing values. Offer one primary action to send the change. | Keep the current profile until confirmation. Show a busy state during conflicting jobs. |
| Review | Clear sensitive input after sending. Show where confirmation happens. | Summarize add, replace or remove without the secret. Explain affected data and automatic connections. Offer Confirm and Cancel. |
| Apply | Explain that losing the temporary hotspot is expected. Direct users to the device for the result. | Show reconnecting, saved or failed. Report service access separately. On failure preserve the prior profile and offer Retry. |
| Handoff | Explain how to revoke access at the provider when necessary. | Provide a separate Remove action with confirmation. Explain whether local history stays. Forgetting Wi-Fi must not silently sign everyone out. |

For provider sign-in, use the supported authorization flow instead of inventing
a portal. For managed deployment identify the administrator and the user-visible
completion state. A maintenance-only action belongs in a separate operator guide.

## Visual and interaction checks

- Put platform identity and device ID at the top. Keep app identity in its card. Keep language switching separate
  from the device language setting. Use one column on phones. Verify long names,
  a visible keyboard, and localized copy at 320 and 390 CSS pixels.
- A Vibe-style reference uses background `#090A0B`, cards `#191B1D`, fields
  `#272A2D`, foreground `#F3F4F2`, muted text `#B2B7BA`, accent `#FF6439`
  and destructive action `#FF8A85`. Use a light primary button with dark text.
  Pair colors with labels or icons. These are examples, not a new theme API.
- On the 480×480 display keep the entire QR quiet zone and touch targets clear
  of the R60 corners. Make pairing, confirmation and final status separate
  screens when content would overlap. Include a return path on each.
- Exercise expired pairing, wrong target, unreachable service, invalid access,
  cancelled edits and retry. Screenshots and fixtures use synthetic identities
  and nonfunctional pairing codes. Never capture a live pairing session.
