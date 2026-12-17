# TB371FC LineageOS 23 Jelly External-Scheme Fix Verification

## Environment

- **Device / OS**: Lenovo TB371FC, LineageOS 23 / Android 16
- **Stock Browser**: `org.lineageos.jelly` (`versionName=16`, `versionCode=36`, `/system/product/app/Jelly`)
- **System WebView**: `com.android.webview` (`142.0.7444.138`)
- **Upstream Source**: `LineageOS/android_packages_apps_Jelly@lineage-23.0`
- **Patched File**: `app/src/main/java/org/lineageos/jelly/webview/WebClient.kt`
- **Rollback-able Test Build**: `org.lineageos.jelly.dev` (`Jelly-lineage23-tb371fc-scheme-fix-debug.apk`, side-by-side install; not committed to Git). Roll back with:
  ```bash
  adb uninstall org.lineageos.jelly.dev
  ```

## Root Cause & Fix Summary (`WebClient.kt`)

In stock Jelly, `shouldOverrideUrlLoading()` allowed non-WebView external schemes (such as `baiduboxapp://` or `intent:`) to fall through to WebView (producing `ERR_UNKNOWN_URL_SCHEME`) when no handler matched, when `resolveActivity()` was filtered by Android 11+ (`targetSdk=36`) package visibility, or when a page auto-redirected without a user gesture. Additionally, `!request.isRedirect` was evaluated *after* `startActivityForUrl(view, url)`.

`jelly-external-scheme-fix.patch` fixes this in `WebClient.kt`:

1. **Separate non-WebView external schemes early**: Checks `!isWebViewScheme(url)` (WebView-handled schemes: `blob:` or `UrlUtils.ACCEPTED_URI_SCHEMA`) before `startActivityForUrl()` / `followUrl()`.
2. **Silently block non-gestured or subframe external schemes**: Returns `true` immediately when `!request.isForMainFrame || !request.hasGesture()`, blocking auto-redirects silently without leaving the page or launching external apps.
3. **Preserve incognito isolation**: Never relaxes incognito; in incognito mode, shows one Snackbar (`R.string.error_no_activity_found`) and returns `true`.
4. **Android 11+ (`targetSdk=36`) safe external launch**: Parses via `Intent.parseUri(url, Intent.URI_INTENT_SCHEME)`, enforces `CATEGORY_BROWSABLE`, clears `component = null` and `selector = null`, and calls `context.startActivity(intent)` directly instead of pre-filtering with `resolveActivity()`.
5. **Validated `browser_fallback_url` only**: Extracts `browser_fallback_url` only for `intent:` URIs (and strips it from the forwarded intent), loading it in WebView only if `isValidHttpFallback()` confirms an `http` or `https` scheme. Non-HTTP(S) fallbacks (e.g., `javascript:`) are rejected.
6. **Single Snackbar on failure, never `ERR_UNKNOWN_URL_SCHEME`**: On `URISyntaxException`, `ActivityNotFoundException`, or `SecurityException` without a valid HTTP(S) fallback, shows one Snackbar (`R.string.error_no_activity_found`) and returns `true`.
7. **Fix redirect check ordering**: Evaluates `!request.isRedirect` *before* `startActivityForUrl(view, url)` in the normal WebView-scheme branch.

## Live Before/After Verification on TB371FC

Verified on the same TB371FC tablet using the deterministic local HTTP harness (`test_server.py` on `127.0.0.1:18080`, automated via `run_jelly_e2e_verify.py`, with optional test handler APK built by `build_handler_apk.ps1` as `com.tb371fc.baidutest`):

| Case | Scenario | Result |
| :--- | :--- | :--- |
| **Before (stock)** | Stock `org.lineageos.jelly` auto-redirect (`baiduboxapp://utils?src=auto`) | **FAIL (reproduced)**: Page replaced with `baiduboxapp://utils?src=auto` (`ERR_UNKNOWN_URL_SCHEME`). |
| **Test 1** | Auto-redirect (`baiduboxapp://`), no handler installed | **PASS**: Stayed on `http://127.0.0.1:18080/index.html`, no Snackbar, no error page. |
| **Test 2** | Manual click (`baiduboxapp://`), no handler installed | **PASS**: Showed one Snackbar (`没有应用可以处理此操作`), stayed on `index.html`. |
| **Test 3 & 3b** | `intent:` with valid HTTP `browser_fallback_url` + Back button | **PASS**: Loaded `fallback_ok.html`; pressing Back returned cleanly to `index.html`. |
| **Test 4** | `intent:` with invalid `javascript:alert(1)` fallback | **PASS**: Fallback rejected, showed one Snackbar, stayed on `index.html`. |
| **Test 5** | Normal HTTP 302 redirect | **PASS**: Loaded `redirect_target.html`. |
| **Test 6** | Auto-redirect (`baiduboxapp://`), WITH `com.tb371fc.baidutest` handler installed | **PASS**: Still blocked; stayed on `index.html`, handler NOT launched. |
| **Test 7** | Manual click (`baiduboxapp://`), WITH `com.tb371fc.baidutest` handler installed | **PASS**: Launched `com.tb371fc.baidutest` (`TB371FC_SCHEME_HANDLER: LAUNCHED_URL=baiduboxapp://utils?src=manual`). |

## Included Files

- `jelly-external-scheme-fix.patch` — Unified diff against `LineageOS/android_packages_apps_Jelly@lineage-23.0` (`WebClient.kt`).
- `test_server.py` — Deterministic local HTTP test server serving all external-scheme, `intent:` fallback, and HTTP 302 test cases.
- `run_jelly_e2e_verify.py` — End-to-end ADB/UIAutomator verification runner for TB371FC.
- `build_handler_apk.ps1` — PowerShell script to build the minimal `com.tb371fc.baidutest` scheme-handler test APK for Tests 6 & 7.
- `VERIFICATION.md` — This summary.
