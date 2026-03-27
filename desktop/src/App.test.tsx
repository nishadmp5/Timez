import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import App from './App';

// Mock Tauri API core invokes
vi.mock('@tauri-apps/api/core', () => ({
  invoke: vi.fn((cmd) => {
    if (cmd === 'get_elapsed_time') return Promise.resolve(10);
    if (cmd === 'stop_timer') return Promise.resolve(3600);
    return Promise.resolve();
  })
}));

// Mock global fetch for FastAPI
global.fetch = vi.fn(() =>
  Promise.resolve({
    ok: true,
    json: () => Promise.resolve([
      { id: 1, project_id: 1, title: 'Test Task 1', allotted_seconds: 3600, logged_time_seconds: 0 }
    ]),
  })
) as any;

describe('Timez React UI', () => {
  it('renders the sidebar correctly', async () => {
    render(<App />);
    expect(await screen.findByText('Timez')).toBeTruthy();
    expect(await screen.findByText('Employee Tracking')).toBeTruthy();
  });

  it('fetches and displays tasks from backend API', async () => {
    render(<App />);
    expect(await screen.findByText('Test Task 1')).toBeTruthy();
  });
});
