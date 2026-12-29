import { todayAppointments } from './dummy/appointments.ts';
import { newComplaintCount } from './dummy/complaints.ts';
import { listPatients } from './dummy/patientRecords.ts';
import { staffHeader } from './staff.ts';

export const staffHome = (username: string) => ({
	header: staffHeader(username),
	patientCount: listPatients().length,
	complaintCount: newComplaintCount(),
	appointments: todayAppointments()
});
