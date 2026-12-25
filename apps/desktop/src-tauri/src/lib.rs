//! ReelForge desktop shell.
//! Starts the bundled video engine (a Python program frozen with PyInstaller, shipped in the
//! app's resources under `engine/`) on 127.0.0.1:8756, shows the web UI, and stops the engine
//! when the app closes. All video work happens on this computer, so no server is needed.

use std::path::PathBuf;
use std::process::{Child, Command, Stdio};
use std::sync::Mutex;
use tauri::{Manager, RunEvent};

struct Engine(Mutex<Option<Child>>);

fn engine_path(app: &tauri::AppHandle) -> Option<PathBuf> {
    let exe = if cfg!(windows) { "reelforge-engine.exe" } else { "reelforge-engine" };
    let dir = app.path().resource_dir().ok()?.join("engine");
    let p = dir.join(exe);
    p.exists().then_some(p)
}

fn start_engine(app: &tauri::AppHandle) -> Option<Child> {
    let exe = engine_path(app)?;
    let log_dir = app.path().app_log_dir().ok();
    let mut cmd = Command::new(&exe);
    cmd.args(["serve", "--host", "127.0.0.1", "--port", "8756"])
        .current_dir(exe.parent()?)
        .stdin(Stdio::null());
    if let Some(dir) = log_dir {
        let _ = std::fs::create_dir_all(&dir);
        if let Ok(f) = std::fs::File::create(dir.join("engine.log")) {
            if let Ok(f2) = f.try_clone() {
                cmd.stdout(f).stderr(f2);
            }
        }
    }
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        const CREATE_NO_WINDOW: u32 = 0x0800_0000;
        cmd.creation_flags(CREATE_NO_WINDOW);
    }
    cmd.spawn().ok()
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    let app = tauri::Builder::default()
        .plugin(tauri_plugin_opener::init())
        .manage(Engine(Mutex::new(None)))
        .setup(|app| {
            // In `tauri dev` you can run the engine yourself (python -m engine serve); it's
            // only auto-started when the bundled copy exists.
            let child = start_engine(app.handle());
            *app.state::<Engine>().0.lock().unwrap() = child;
            Ok(())
        })
        .build(tauri::generate_context!())
        .expect("error while building ReelForge");

    app.run(|handle, event| {
        if let RunEvent::Exit = event {
            if let Some(mut child) = handle.state::<Engine>().0.lock().unwrap().take() {
                let _ = child.kill();
            }
        }
    });
}
