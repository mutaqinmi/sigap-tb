import { SPECIMEN_CODE } from '#lib/specimenCode.ts';

const PREFIX = 'SIGAP-TB:';

// Text inside a sample QR: SIGAP-TB:<sample code>
export const specimenQrText = (code: string) => `${PREFIX}${code}`;

export function parseSpecimenQr(text: string) {
	const value = text.trim();
	if (!value.startsWith(PREFIX)) return null;
	const code = value.slice(PREFIX.length);
	return SPECIMEN_CODE.test(code) ? code : null;
}
