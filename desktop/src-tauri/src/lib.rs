use tauri::{State, Manager, Emitter};
use std::sync::Mutex;
use chrono::Utc;
use notify_rust::Notification;
use tauri_plugin_positioner::{WindowExt, Position};
use tauri::tray::TrayIconBuilder;

struct AppState {
    active_task_id: Mutex<Option<i32>>,
    start_timestamp: Mutex<Option<i64>>,
    allotted_time: Mutex<Option<i64>>,
}

#[tauri::command]
fn start_timer(task_id: i32, allotted_seconds: i64, state: State<'_, AppState>) -> Result<(), String> {
    *state.active_task_id.lock().unwrap() = Some(task_id);
    *state.start_timestamp.lock().unwrap() = Some(Utc::now().timestamp());
    *state.allotted_time.lock().unwrap() = Some(allotted_seconds);

    Notification::new()
        .summary("Timez")
        .body(&format!("Started tracking task #{}", task_id))
        .show()
        .unwrap_or_default();

    Ok(())
}

#[tauri::command]
fn stop_timer(state: State<'_, AppState>) -> Result<i64, String> {
    let mut active = state.active_task_id.lock().unwrap();
    let mut start = state.start_timestamp.lock().unwrap();
    let mut allotted = state.allotted_time.lock().unwrap();

    let duration = if let Some(st) = *start {
        Utc::now().timestamp() - st
    } else {
        0
    };

    *active = None;
    *start = None;
    *allotted = None;

    Notification::new()
        .summary("Timez")
        .body("Timer stopped. Syncing...")
        .show()
        .unwrap_or_default();

    Ok(duration)
}

#[tauri::command]
fn get_elapsed_time(state: State<'_, AppState>) -> Result<i64, String> {
    let start = state.start_timestamp.lock().unwrap();
    if let Some(st) = *start {
        Ok(Utc::now().timestamp() - st)
    } else {
        Ok(0)
    }
}

fn spawn_timer_checker(app_handle: tauri::AppHandle) {
    tauri::async_runtime::spawn(async move {
        let mut half_triggered = false;
        let mut eighty_triggered = false;
        let mut full_triggered = false;

        loop {
            tokio::time::sleep(tokio::time::Duration::from_secs(5)).await;
            
            let state = app_handle.state::<AppState>();
            let start = *state.start_timestamp.lock().unwrap();
            let allotted = *state.allotted_time.lock().unwrap();

            if let (Some(st), Some(al)) = (start, allotted) {
                let elapsed = Utc::now().timestamp() - st;
                
                if elapsed >= al / 2 && !half_triggered {
                    Notification::new().summary("Timez").body("50% of allotted time reached!").show().unwrap_or_default();
                    half_triggered = true;
                }
                if elapsed >= (al as f64 * 0.8) as i64 && !eighty_triggered {
                    Notification::new().summary("Timez").body("80% of allotted time reached!").show().unwrap_or_default();
                    eighty_triggered = true;
                }
                if elapsed >= al && !full_triggered {
                    Notification::new().summary("Timez").body("Time exhausted! You are now in overtime.").show().unwrap_or_default();
                    full_triggered = true;
                }
            } else {
                half_triggered = false;
                eighty_triggered = false;
                full_triggered = false;
            }
        }
    });
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_positioner::init())
        .manage(AppState {
            active_task_id: Mutex::new(None),
            start_timestamp: Mutex::new(None),
            allotted_time: Mutex::new(None),
        })
        .invoke_handler(tauri::generate_handler![start_timer, stop_timer, get_elapsed_time])
        .setup(|app| {
            spawn_timer_checker(app.handle().clone());
            
            #[cfg(desktop)]
            {
                TrayIconBuilder::new()
                    .on_tray_icon_event(|tray, event| {
                        tauri_plugin_positioner::on_tray_event(tray.app_handle(), &event);
                    })
                    .build(app)?;
            }
            Ok(())
        })
        .on_window_event(|window, event| match event {
            tauri::WindowEvent::CloseRequested { api, .. } => {
                window.hide().unwrap();
                api.prevent_close();
            }
            _ => {}
        })
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_internal_timer_boundaries() {
        let allotted = 3600;
        let half = allotted / 2;
        assert_eq!(half, 1800);

        let eighty = (allotted as f64 * 0.8) as i64;
        assert_eq!(eighty, 2880);
    }
}
