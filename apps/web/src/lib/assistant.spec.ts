import { describe, expect, it } from 'vitest';
import { replyTo } from './assistant.ts';

describe('replyTo', () => {
	it('escalates coughing blood, even when a schedule or medicine is mentioned', () => {
		expect(replyTo('Sudah minum obat 3 bulan tapi masih batuk darah').kind).toBe('urgent');
		expect(replyTo('Sebelum jadwal kontrol saya sesak').kind).toBe('urgent');
	});

	it('puts thoughts of self-harm first', () => {
		expect(replyTo('Saya sesak dan ingin mati saja').kind).toBe('crisis');
	});

	it('gives no medicine advice', () => {
		const reply = replyTo('Mual setiap pagi setelah minum obat');
		expect(reply.kind).toBe('medicine');
		expect(reply.text).toContain('tidak bisa memberi saran');
	});

	it('notes anything else', () => {
		expect(replyTo('Saya agak capek').kind).toBe('note');
	});
});
