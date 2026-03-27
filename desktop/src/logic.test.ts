import { describe, it, expect } from 'vitest';

export function formatTime(secs: number) {
  const h = Math.floor(secs / 3600);
  const m = Math.floor((secs % 3600) / 60);
  const s = secs % 60;
  return `${h.toString().padStart(2,'0')}:${m.toString().padStart(2,'0')}:${s.toString().padStart(2,'0')}`;
}

describe('Time Management Logic', () => {
    it('formats 1 hour, 1 minute, 5 seconds', () => {
        expect(formatTime(3665)).toBe('01:01:05');
    });
    it('formats under a minute correctly', () => {
        expect(formatTime(34)).toBe('00:00:34');
    });
    it('formats exact limits', () => {
        expect(formatTime(3600)).toBe('01:00:00');
        expect(formatTime(0)).toBe('00:00:00');
    });
});
