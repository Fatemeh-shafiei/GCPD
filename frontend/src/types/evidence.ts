/**
 * Evidence types matching backend EvidenceType choices
 */
export const EvidenceType = {
  TESTIMONY: "testimony",
  BIOLOGICAL: "biological",
  VEHICLE: "vehicle",
  IDENTIFICATION: "identification",
  OTHER: "other",
} as const;

export type EvidenceType = (typeof EvidenceType)[keyof typeof EvidenceType];

/**
 * Biological sample types
 */
export const SampleType = {
  BLOOD: "blood",
  HAIR: "hair",
  FINGERPRINT: "fingerprint",
  DNA: "dna",
  OTHER: "other",
} as const;

export type SampleType = (typeof SampleType)[keyof typeof SampleType];

/**
 * Identification document types
 */
export const DocumentType = {
  NATIONAL_ID: "national_id",
  PASSPORT: "passport",
  DRIVER_LICENSE: "driver_license",
} as const;

export type DocumentType = (typeof DocumentType)[keyof typeof DocumentType];

/**
 * Evidence attachment kinds
 */
export const AttachmentKind = {
  IMAGE: "image",
  VIDEO: "video",
  AUDIO: "audio",
  DOCUMENT: "document",
  OTHER: "other",
} as const;

export type AttachmentKind = (typeof AttachmentKind)[keyof typeof AttachmentKind];

/**
 * Evidence attachment interface
 */
export interface EvidenceAttachment {
  id: number;
  kind: AttachmentKind;
  caption: string;
  file_url: string;
  created_at: string;
}

/**
 * Type-specific evidence details
 */
export interface TestimonyDetails {
  witness?: number;
  transcript?: string;
  recording?: string | null;
  documents?: string | null;
}

export interface BiologicalDetails {
  sample_type: SampleType;
  photos?: string | null;
  lab_report?: string | null;
  dna_result?: string;
  database_match?: number | null;
  coroner?: number | null;
  coroner_notes?: string;
}

export interface VehicleDetails {
  number: string;
  is_license: boolean;
  model?: string;
  color?: string;
  photos?: string | null;
  additional_images?: string | null;
  registration_doc?: string | null;
}

export interface IdentificationDetails {
  owner?: number | null;
  document_type: DocumentType;
  document_scan?: string | null;
  document_photo?: string | null;
  key_values: Record<string, string>;
}

export interface OtherEvidenceDetails {
  // No additional fields for other evidence
}

/**
 * Main Evidence interface
 */
export interface Evidence {
  id: number;
  case_id: number;
  title: string;
  description: string;
  evidence_type: EvidenceType;
  recorded_by: number;
  created_at: string;
  updated_at: string;
  details:
    | TestimonyDetails
    | BiologicalDetails
    | VehicleDetails
    | IdentificationDetails
    | OtherEvidenceDetails;
  attachments: EvidenceAttachment[];
}

/**
 * Base payload for creating evidence
 */
export interface BaseEvidencePayload {
  case: number;
  title: string;
  description?: string;
}

/**
 * Testimony evidence payload
 */
export interface TestimonyPayload extends BaseEvidencePayload {
  evidence_type: typeof EvidenceType.TESTIMONY;
  witness_id?: number | null;
  transcript?: string;
  recording?: File | null;
  documents?: File | null;
}

/**
 * Biological evidence payload
 */
export interface BiologicalEvidencePayload extends BaseEvidencePayload {
  evidence_type: typeof EvidenceType.BIOLOGICAL;
  sample_type: SampleType;
  photos?: File | null;
  lab_report?: File | null;
  dna_result?: string;
}

/**
 * Vehicle evidence payload
 */
export interface VehicleEvidencePayload extends BaseEvidencePayload {
  evidence_type: typeof EvidenceType.VEHICLE;
  number: string;
  is_license?: boolean;
  model?: string;
  color?: string;
  vehicle_photos?: File | null;
  vehicle_additional_images?: File | null;
  registration_doc?: File | null;
}

/**
 * Identification evidence payload
 */
export interface IdentificationEvidencePayload extends BaseEvidencePayload {
  evidence_type: typeof EvidenceType.IDENTIFICATION;
  document_type: DocumentType;
  owner_id?: number | null;
  document_scan?: File | null;
  document_photo?: File | null;
  key_values?: Record<string, string>;
}

/**
 * Other evidence payload
 */
export interface OtherEvidencePayload extends BaseEvidencePayload {
  evidence_type: typeof EvidenceType.OTHER;
}

/**
 * Union type for all evidence payloads
 */
export type CreateEvidencePayload =
  | TestimonyPayload
  | BiologicalEvidencePayload
  | VehicleEvidencePayload
  | IdentificationEvidencePayload
  | OtherEvidencePayload;

/**
 * Coroner biological evidence interface
 */
export interface CoronerBiologicalEvidence {
  id: number;
  case: number;
  case_title: string;
  case_location: string;
  title: string;
  description: string;
  sample_type: SampleType;
  photos?: string | null;
  photos_url?: string | null;
  lab_report?: string | null;
  lab_report_url?: string | null;
  dna_result?: string;
  database_match?: number | null;
  coroner?: number | null;
  coroner_notes?: string;
  created_at: string;
  updated_at: string;
}

/**
 * Coroner assigned evidence list item
 */
export interface CoronerAssignedEvidence {
  id: number;
  title: string;
  description: string;
  sample_type: SampleType;
  case: number;
  case_title: string;
  coroner?: number | null;
  created_at: string;
  updated_at: string;
}

/**
 * User-friendly evidence type labels
 */
export const EvidenceTypeLabels: Record<EvidenceType, string> = {
  [EvidenceType.TESTIMONY]: "Witness Testimony",
  [EvidenceType.BIOLOGICAL]: "Biological/Medical Evidence",
  [EvidenceType.VEHICLE]: "Vehicle",
  [EvidenceType.IDENTIFICATION]: "Identification Document",
  [EvidenceType.OTHER]: "Other Item",
};

/**
 * User-friendly sample type labels
 */
export const SampleTypeLabels: Record<SampleType, string> = {
  [SampleType.BLOOD]: "Blood",
  [SampleType.HAIR]: "Hair",
  [SampleType.FINGERPRINT]: "Fingerprint",
  [SampleType.DNA]: "DNA",
  [SampleType.OTHER]: "Other",
};

/**
 * User-friendly document type labels
 */
export const DocumentTypeLabels: Record<DocumentType, string> = {
  [DocumentType.NATIONAL_ID]: "National ID",
  [DocumentType.PASSPORT]: "Passport",
  [DocumentType.DRIVER_LICENSE]: "Driver's License",
};

/**
 * Helper to get evidence type icon
 */
export const getEvidenceTypeIcon = (type: EvidenceType): string => {
  switch (type) {
    case EvidenceType.TESTIMONY:
      return "user";
    case EvidenceType.BIOLOGICAL:
      return "experiment";
    case EvidenceType.VEHICLE:
      return "car";
    case EvidenceType.IDENTIFICATION:
      return "idcard";
    case EvidenceType.OTHER:
      return "file";
    default:
      return "file";
  }
};
