// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project

//! Desktop app of template-polyglot: the web app's static build in a native
//! window, through the system webview (Tauri).

use tauri::Manager;

/// The product name in the title bar.
pub const PRODUCT: &str = "template-polyglot";

/// The main window's title: the product name and the app's version.
#[must_use]
pub fn title() -> String {
    format!("{PRODUCT} {}", env!("CARGO_PKG_VERSION"))
}

/// Build the app and run it until its last window closes.
///
/// # Panics
///
/// When the system webview cannot start.
pub fn run() {
    tauri::Builder::default()
        .setup(|app| {
            if let Some(window) = app.get_webview_window("main") {
                window.set_title(&title())?;
            }
            Ok(())
        })
        .run(tauri::generate_context!())
        .unwrap_or_else(|error| panic!("the desktop app failed to start: {error}"));
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn title_names_the_product_and_version() {
        assert_eq!(title(), format!("{PRODUCT} {}", env!("CARGO_PKG_VERSION")));
    }
}
