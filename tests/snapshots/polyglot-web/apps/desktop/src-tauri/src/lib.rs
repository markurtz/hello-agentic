// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-web project

//! Desktop app of hello-agentic-polyglot-web: the web app's static build in a native
//! window, through the system webview (Tauri).

use tauri::Manager;

/// The product name in the title bar.
pub const PRODUCT: &str = "hello-agentic-polyglot-web";

/// The main window's title: the product name and the app's version.
#[must_use]
pub fn title() -> String {
    format!("{PRODUCT} {}", env!("CARGO_PKG_VERSION"))
}

/// Attach shared setup hooks to a Tauri builder (runtime or mock).
fn configure<R: tauri::Runtime>(builder: tauri::Builder<R>) -> tauri::Builder<R> {
    builder.setup(|app| {
        if let Some(window) = app.get_webview_window("main") {
            window.set_title(&title())?;
        }
        Ok(())
    })
}

/// Build the app and run it until its last window closes.
///
/// # Panics
///
/// When the system webview cannot start.
pub fn run() {
    configure(tauri::Builder::default())
        .run(tauri::generate_context!())
        .unwrap_or_else(|error| panic!("the desktop app failed to start: {error}"));
}

#[cfg(test)]
mod tests {
    use super::*;

    fn ipc_url() -> tauri::Url {
        if cfg!(any(windows, target_os = "android")) {
            "http://tauri.localhost"
        } else {
            "tauri://localhost"
        }
        .parse()
        .expect("valid IPC origin URL")
    }

    fn ipc_request(cmd: &str, url: tauri::Url) -> tauri::webview::InvokeRequest {
        tauri::webview::InvokeRequest {
            cmd: cmd.into(),
            callback: tauri::ipc::CallbackFn(0),
            error: tauri::ipc::CallbackFn(1),
            url,
            body: tauri::ipc::InvokeBody::default(),
            headers: tauri::http::HeaderMap::default(),
            invoke_key: tauri::test::INVOKE_KEY.to_string(),
        }
    }

    #[test]
    fn title_names_the_product_and_version() {
        assert_eq!(title(), format!("{PRODUCT} {}", env!("CARGO_PKG_VERSION")));
    }

    #[test]
    fn app_builds_with_real_capabilities_and_enforces_ipc_policy() {
        let app = configure(tauri::test::mock_builder())
            .build(tauri::generate_context!())
            .expect("Tauri app builds with generated context");
        let webview = tauri::WebviewWindowBuilder::new(&app, "main", tauri::WebviewUrl::default())
            .build()
            .expect("main mock window builds");
        assert_eq!(webview.label(), "main");
        assert!(app.get_webview_window("main").is_some());
        webview.set_title(&title()).expect("window title updates");

        let allowed =
            tauri::test::get_ipc_response(&webview, ipc_request("plugin:window|title", ipc_url()));
        assert!(
            allowed.is_ok(),
            "capabilities/default.json must allow core:default commands for local origin"
        );

        let denied =
            tauri::test::get_ipc_response(&webview, ipc_request("plugin:window|close", ipc_url()));
        assert!(
            denied.is_err(),
            "capabilities/default.json must deny unpermitted IPC commands"
        );

        let remote_url: tauri::Url = "https://example.com".parse().expect("valid remote URL");
        let remote_denied = tauri::test::get_ipc_response(
            &webview,
            ipc_request("plugin:window|title", remote_url),
        );
        assert!(
            remote_denied.is_err(),
            "capabilities/default.json (local: true) must deny remote origins"
        );
    }
}
