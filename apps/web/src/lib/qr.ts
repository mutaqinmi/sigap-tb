import { SPECIMEN_CODE } from '#lib/specimenCode.ts';

const PREFIX = 'SIGAP-TB:';

// Text inside a sample QR: SIGAP-TB:<sample code>
export const specimenQrText = (code: string) => `${PREFIX}${code}`;

export function parseSpecimenQr(text: string) {
	const value = text.trim();
	const code = value.startsWith(PREFIX) ? value.slice(PREFIX.length) : value;
	return SPECIMEN_CODE.test(code) ? code : null;
}
