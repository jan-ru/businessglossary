import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { tokensCss } from '../../scripts/tokens.js';

const read = (path: string) => readFileSync(new URL(path, import.meta.url), 'utf8');

describe('the colours', () => {
	it('are the pinned design tokens, Morning Horizon in light and Evening Horizon in dark', () => {
		expect(read('./tokens.css')).toBe(tokensCss());
		expect(tokensCss()).toContain('--accent: light-dark(#0064D9, #008FFF);');
	});
	it('are not written by hand in the stylesheet', () => {
		expect(read('../app.css')).not.toMatch(/#[0-9a-f]{3,8}\b/i);
	});
});
