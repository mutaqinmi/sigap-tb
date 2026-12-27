// Stands in for the patients registered by the Programer TB.
// Synthetic only: names are made up and no NIK starts with a real province code (99).
export type Patient = {
	code: string; // used in URLs, so the NIK never ends up in an address or a server log
	nik: string;
	name: string;
	sex: 'Laki-laki' | 'Perempuan';
	birthDate: string;
	// Empty when it was not recorded at registration
	phone?: string;
};

export const PATIENTS: Patient[] = [
	{
		code: 'P-0712A',
		nik: '9901011503940001',
		name: 'Fajar Ramadhan',
		sex: 'Laki-laki',
		birthDate: '1994-03-15',
		phone: '080000000001'
	},
	{
		code: 'P-0711A',
		nik: '9901012208810002',
		name: 'Pasien Contoh Dua',
		sex: 'Perempuan',
		birthDate: '1981-08-22',
		phone: '080000000002'
	},
	{
		code: 'P-0710B',
		nik: '9901020507990003',
		name: 'Pasien Contoh Tiga',
		sex: 'Laki-laki',
		birthDate: '1999-07-05'
	},
	{
		code: 'P-0709C',
		nik: '9902031011880004',
		name: 'Pasien Contoh Empat',
		sex: 'Laki-laki',
		birthDate: '1988-11-10',
		phone: '080000000004'
	},
	{
		code: 'P-0708D',
		nik: '9902044207750005',
		name: 'Pasien Contoh Lima',
		sex: 'Perempuan',
		birthDate: '1975-07-02'
	},
	{
		code: 'P-0707E',
		nik: '9903054908020006',
		name: 'Pasien Contoh Enam',
		sex: 'Perempuan',
		birthDate: '2002-08-09',
		phone: '080000000006'
	}
];

export const findPatient = (nik: string) => PATIENTS.find((item) => item.nik === nik);

export const searchPatients = (digits: string) =>
	PATIENTS.filter((item) => item.nik.startsWith(digits)).slice(0, 4);

export const ageOf = (patient: Patient) =>
	Math.floor((Date.now() - Date.parse(patient.birthDate)) / (365.25 * 24 * 60 * 60 * 1000));
