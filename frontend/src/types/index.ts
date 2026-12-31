export type Role = "admin" | "doctor" | "nurse" | "patient";

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: Role;
  department: string;
  specialty: string;
  is_active: boolean;
  created_at: string;
}

export interface Patient {
  id: string;
  mrn: string;
  full_name: string;
  date_of_birth: string;
  sex: "female" | "male" | "other";
  blood_type: string;
  phone: string;
  email: string;
  emergency_contact: string;
  primary_physician_id: string | null;
  primary_physician_name?: string | null;
  status: "active" | "discharged" | "inactive";
  allergy_count?: number;
  active_rx_count?: number;
  created_at: string;
  updated_at: string;
}

export interface Allergy {
  id: string;
  patient_id: string;
  substance: string;
  reaction: string;
  severity: "mild" | "moderate" | "severe";
  recorded_at: string;
}

export interface Condition {
  id: string;
  patient_id: string;
  name: string;
  icd_code: string;
  status: "active" | "resolved" | "chronic";
  diagnosed_at: string;
}

export interface VitalRecord {
  id: string;
  patient_id: string;
  heart_rate_bpm: number;
  systolic_bp: number;
  diastolic_bp: number;
  temperature_c: number;
  spo2_pct: number;
  respiratory_rate: number;
  recorded_at: string;
}

export interface ClinicalNote {
  id: string;
  patient_id: string;
  author_name?: string | null;
  note_type: "soap" | "progress" | "discharge" | "triage";
  summary: string;
  content: string;
  created_at: string;
}

export interface SafetyWarning {
  type: string;
  severity: string;
  related_to: string;
  message: string;
}

export interface Prescription {
  id: string;
  patient_id: string;
  patient_name?: string;
  patient_mrn?: string;
  prescriber_name?: string | null;
  medication: string;
  dosage: string;
  frequency: string;
  route: string;
  refills_remaining: number;
  status: "active" | "completed" | "discontinued";
  warnings: SafetyWarning[];
  instructions: string;
  prescribed_at: string;
}

export interface Appointment {
  id: string;
  patient_id: string;
  patient_name?: string;
  patient_mrn?: string;
  provider_id: string;
  provider_name?: string;
  department: string;
  reason: string;
  scheduled_start: string;
  duration_minutes: number;
  room: string;
  status: "scheduled" | "checked_in" | "in_progress" | "completed" | "cancelled";
  notes: string;
}

export interface PatientChart extends Patient {
  allergies: Allergy[];
  conditions: Condition[];
  vitals: VitalRecord[];
  notes: ClinicalNote[];
  prescriptions: Prescription[];
  appointments: Appointment[];
}

export interface TriageRecord {
  id: string;
  patient_id: string;
  patient_name: string;
  patient_mrn: string;
  assessed_by_name?: string | null;
  chief_complaint: string;
  heart_rate_bpm: number;
  systolic_bp: number;
  diastolic_bp: number;
  temperature_c: number;
  spo2_pct: number;
  respiratory_rate: number;
  pain_score: number;
  red_flags: string[];
  acuity_level: number;
  priority_label: string;
  rationale: string[];
  recommended_wait_minutes: number;
  status: "waiting" | "in_care" | "escalated" | "resolved";
  created_at: string;
}

export interface StaffMember extends User {
  shifts: {
    id: string;
    day_of_week: string;
    shift_start: string;
    shift_end: string;
    clinic_room: string;
    max_slots: number;
  }[];
  upcoming_appointments: number;
}

export interface OverviewMetrics {
  kpis: {
    active_patients: number;
    open_appointments: number;
    waiting_triage: number;
    critical_triage: number;
    active_prescriptions: number;
    clinical_staff: number;
  };
  triage_by_acuity: { level: number; count: number }[];
  department_load: { department: string; total: number; active: number }[];
  appointments_by_status: Record<string, number>;
}

export interface AuditEntry {
  seq: number;
  id: string;
  actor_email: string;
  actor_role: string;
  action: string;
  entity_type: string;
  entity_id: string;
  details: Record<string, unknown>;
  prev_hash: string;
  entry_hash: string;
  created_at: string;
}

export interface AuditVerifyResult {
  valid: boolean;
  checked: number;
  total: number;
  head_hash?: string;
  broken_at_seq?: number | null;
  reason?: string | null;
}
