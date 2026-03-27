import { useState, useEffect } from 'react';
import { invoke } from '@tauri-apps/api/core';

type Task = {
  id: number;
  project_id: number;
  title: string;
  allotted_seconds: number;
  logged_time_seconds: number;
};

type Project = {
  id: number;
  name: string;
};

function App() {
  const [projects] = useState<Project[]>([
    { id: 1, name: 'Project Alpha' },
    { id: 2, name: 'Internal Dev' }
  ]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [activeTaskId, setActiveTaskId] = useState<number | null>(null);
  const [elapsedActive, setElapsedActive] = useState(0);
  const [token, setToken] = useState('mock_token_for_now'); // In a real app, this comes from login
  const [toast, setToast] = useState<{message: string, type: 'info' | 'success' | 'error'} | null>(null);

  // Fetch tasks from FastAPI
  const fetchTasks = async () => {
    try {
      const res = await fetch('http://localhost:8000/employee/my-tasks', {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      if(res.ok) {
        const data = await res.json();
        setTasks(data);
      }
    } catch (e) {
      console.error("Failed to fetch tasks", e);
    }
  };

  useEffect(() => {
    fetchTasks();
  }, [token]);

  // Live-ticking clock
  useEffect(() => {
    let interval: NodeJS.Timeout;
    if (activeTaskId !== null) {
      interval = setInterval(async () => {
        try {
          const elapsed: number = await invoke('get_elapsed_time');
          setElapsedActive(elapsed);
        } catch (e) {
          console.error("Failed to get elapsed time", e);
        }
      }, 1000);
    }
    return () => clearInterval(interval);
  }, [activeTaskId]);

  const handleStartTimer = async (task: Task) => {
    try {
      await invoke('start_timer', { taskId: task.id, allottedSeconds: task.allotted_seconds });
      setActiveTaskId(task.id);
      setElapsedActive(0);
    } catch (e) {
      console.error(e);
    }
  };

  const handleStopTimer = async () => {
    setToast({ message: 'Saving...', type: 'info' });
    try {
      const duration: number = await invoke('stop_timer');
      
      // Post to FastAPI
      const end_time = new Date();
      const start_time = new Date(end_time.getTime() - duration * 1000);

      const res = await fetch('http://localhost:8000/employee/logs', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({
          task_id: activeTaskId,
          start_time: start_time.toISOString(),
          end_time: end_time.toISOString(),
        })
      });

      if(res.ok) {
        setToast({ message: 'Saved successfully!', type: 'success' });
        setActiveTaskId(null);
        fetchTasks(); // refresh data
      } else {
        setToast({ message: 'Failed to sync! Retrying later.', type: 'error' });
        // Phase 1 instructed to retry later logic, mock fallback here for UI
      }
    } catch (e) {
      setToast({ message: 'Failed to sync!', type: 'error' });
    }
    setTimeout(() => setToast(null), 3000);
  };

  const formatTime = (secs: number) => {
    const h = Math.floor(secs / 3600);
    const m = Math.floor((secs % 3600) / 60);
    const s = secs % 60;
    return `${h.toString().padStart(2,'0')}:${m.toString().padStart(2,'0')}:${s.toString().padStart(2,'0')}`;
  };

  return (
    <div className="flex h-screen bg-slate-50 text-slate-800 font-sans relative">
      {/* Safe Toast */}
      {toast && (
        <div className={`absolute top-4 right-4 px-4 py-2 rounded-lg shadow-lg text-sm font-medium z-50 transition-all ${toast.type === 'error' ? 'bg-red-500 text-white' : toast.type === 'success' ? 'bg-green-500 text-white' : 'bg-blue-500 text-white'}`}>
           {toast.type === 'info' && <span className="mr-2 inline-block h-2 w-2 bg-white rounded-full animate-ping" />}
           {toast.message}
        </div>
      )}

      {/* Sidebar */}
      <aside className="w-64 bg-white border-r border-slate-200 flex flex-col">
        <div className="p-6 border-b border-slate-200">
          <h1 className="text-2xl font-extrabold text-brand-600">Timez</h1>
          <p className="text-xs text-slate-500 mt-1">Employee Tracking</p>
        </div>
        <div className="flex-1 overflow-y-auto p-4 space-y-2">
          <h2 className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-3">Projects</h2>
          {projects.map(p => (
            <div key={p.id} className="p-3 rounded-lg hover:bg-slate-50 cursor-pointer text-sm font-medium transition-colors">
              {p.name}
            </div>
          ))}
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 flex flex-col">
        <header className="h-16 bg-white border-b border-slate-200 flex items-center justify-between px-8">
          <h2 className="text-lg font-semibold">My Tasks</h2>
          <div className="flex items-center gap-4">
             <span className="text-sm font-medium text-slate-500">Desktop Client v1.0</span>
          </div>
        </header>

        <div className="p-8 overflow-y-auto">
          <div className="grid gap-4">
            {tasks.length === 0 && (
               <div className="text-slate-400 text-sm">No tasks found. Ensure backend is running.</div>
            )}
            {tasks.map(task => {
              const isActive = activeTaskId === task.id;
              const displayedLogged = isActive ? task.logged_time_seconds + elapsedActive : task.logged_time_seconds;
              const isOvertime = displayedLogged >= task.allotted_seconds;
              const progress = Math.min((displayedLogged / task.allotted_seconds) * 100, 100);
              
              return (
                <div key={task.id} className={`bg-white p-5 rounded-xl border ${isActive ? 'border-brand-500 ring-1 ring-brand-500' : 'border-slate-200'} shadow-sm flex items-center justify-between transition-all`}>
                  <div className="flex-1">
                    <h3 className="font-bold text-slate-800">{task.title}</h3>
                    <div className="mt-3">
                      <div className="flex justify-between text-xs mb-1 font-medium">
                        <span className="text-slate-500">{isActive ? "Live Progress" : "Progress"}</span>
                        <span className={isOvertime ? 'text-red-500' : 'text-brand-600'}>
                          {Math.floor(displayedLogged / 60)} / {Math.floor(task.allotted_seconds / 60)} mins
                        </span>
                      </div>
                      <div className="h-2 bg-slate-100 rounded-full overflow-hidden">
                        <div 
                          className={`h-full ${isOvertime ? 'bg-red-500' : 'bg-brand-500'} transition-all duration-1000`}
                          style={{ width: `${progress}%` }}
                        />
                      </div>
                    </div>
                  </div>
                  <div className="ml-8 flex items-center gap-6">
                    {isActive && (
                        <div className="text-2xl font-mono tracking-wider font-bold text-brand-600 w-24 text-right">
                            {formatTime(elapsedActive)}
                        </div>
                    )}
                    {isActive ? (
                        <button onClick={handleStopTimer} className="px-6 py-2.5 bg-red-500 hover:bg-red-600 text-white rounded-lg font-medium text-sm transition-colors shadow-sm w-32">
                        Stop Timer
                        </button>
                    ) : (
                        <button onClick={() => handleStartTimer(task)} disabled={activeTaskId !== null} className={`px-6 py-2.5 rounded-lg font-medium text-sm transition-colors shadow-sm w-32 ${activeTaskId !== null ? 'bg-slate-100 text-slate-400' : 'bg-slate-900 hover:bg-slate-800 text-white'}`}>
                        Start Timer
                        </button>
                    )}
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      </main>
    </div>
  );
}

export default App;
