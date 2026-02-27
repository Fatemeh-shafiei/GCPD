export const BoardItemType = {
  EVIDENCE: "evidence",
  PERSON: "person",
  LOCATION: "location",
  OTHER: "other",
} as const;

export type BoardItemTypeValue =
  (typeof BoardItemType)[keyof typeof BoardItemType];

export interface BoardDetective {
  id: number;
  username: string;
  first_name: string;
  last_name: string;
}

export interface BoardItem {
  id: number;
  board: number;
  item_type: BoardItemTypeValue;
  title: string;
  description: string;
  related_evidence: number | null;
  related_person: number | null;
}

export interface BoardConnection {
  id: number;
  board: number;
  from_item: number;
  to_item: number;
}

export interface Board {
  id: number;
  case: number | null;
  detective: BoardDetective | null;
  title: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  items: BoardItem[];
  connections: BoardConnection[];
}

export interface CreateBoardItemPayload {
  item_type: BoardItemTypeValue;
  title: string;
  description?: string;
  related_evidence?: number | null;
  related_person?: number | null;
}

export interface UpdateBoardItemPayload {
  item_type?: BoardItemTypeValue;
  title?: string;
  description?: string;
  related_evidence?: number | null;
  related_person?: number | null;
}

export interface CreateBoardConnectionPayload {
  from_item: number;
  to_item: number;
}
