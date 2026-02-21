# Database Models Documentation

## Apps and Models

| App | Models |
|-----|--------|
| **accounts** | User, Role |
| **complaints** | Complaint |
| **cases** | Case (abstract), ComplaintCase, CrimeSceneCase, Suspect |
| **evidence** | Evidence (abstract), Testimony, Biological, Vehicle, Identification, OtherEvidence |
| **detective_board** | DetectiveBoard, BoardItem, BoardConnection |
| **interrogations** | Interrogation |
| **trials** | Trial, Defendant, Verdict |
| **rewards** | Report, Reward |
| **payments** | Payment |
| **core** | (constants, utils, permissions) |

## Model Relationships

### User Relationships
- **Many-to-One** to `Role`: Each user has one main role
- **One-to-Many** to `Complaint` (as complainant, assigned_cadet, assigned_officer)
- **One-to-Many** to `Case` (as complainant, captain, sergent , detedtive)
- **One-to-Many** to `CrimeSceneCase` (as reporting_officer)
- **One-to-Many** to `Evidence` (as recorded_by, verified_by)
- **One-to-Many** to `Testimony` (as witness)
- **One-to-Many** to `Biological` (as database_match, corenary)
- **One-to-Many** to `Identification` (as owner)
- **One-to-Many** to `Interrogation` (as suspect)
- **One-to-Many** to `Trial` (as judge)
- **One-to-Many** to `Report` (as informant, reviewer)
- **One-to-Many** to `Suspect`: Each user can be a suspect in multiple cases

### Role Relationships
- **One-to-Many** to `User`: Each role can be assigned to multiple users
- **One-to-One** to Django `Group`: Each role maps to a Group for permission management

### Complaint Relationships
- **Many-to-Many** to `User` (complainant)
- **Many-to-One** to `User` (assigned_cadet)
- **Many-to-One** to `User` (assigned_officer)
- **One-to-One** to `ComplaintCase` (when approved)

### Case (Abstract) Relationships
- **Many-to-Many** to `User` (complainant)
- **Many-to-One** to `User` (detective, sergeant, captain)
- **One-to-Many** to `Evidence`
- **One-to-One** to `DetectiveBoard`
- **One-to-Many** to `Suspect`
- **One-to-Many** to `Interrogation`
- **One-to-One** to `Trial`

### CrimeSceneCase Relationships
- **Many-to-One** to `User` (reporting_officer)

### Evidence (Abstract) Relationships
- **Many-to-One** to `Case`
- **Many-to-One** to `User` (recorded_by, verified_by)
- **One-to-One** to specific evidence type table

### Testimony Relationships
- **Many-to-One** to `User` (witness)

### Biological Relationships
- **Many-to-One** to `User` (database_match)
- **Many-to-One** to `User` (coroner)

### Vehicle, Identification, OtherEvidence Relationships
- **Identification**: Many-to-One to `User` (owner)

### DetectiveBoard Relationships
- **One-to-One** to `Case`
- **One-to-Many** to `BoardItem`

### BoardItem Relationships
- **Many-to-One** to `DetectiveBoard`
- **Many-to-One** to `Evidence` (optional)
- **One-to-Many** to `BoardConnection` (as source/target)

### BoardConnection Relationships
- **Many-to-One** to `BoardItem` (from_item)
- **Many-to-One** to `BoardItem` (to_item)

### Suspect Relationships
- **Many-to-One** to `Case`
- **Many-to-One** to `User`
- **One-to-Many** to `Interrogation`
- **One-to-Many** to `Defendant`

### Interrogation Relationships
- **Many-to-One** to `Case`
- **Many-to-One** to `Suspect`

### Trial Relationships
- **One-to-One** to `Case`
- **One-to-One** to `User` (judge)
- **One-to-Many** to `Defendant`

### Defendant Relationships
- **Many-to-One** to `Trial`
- **One-to-One** to `Suspect`
- **One-to-One** to `Verdict`

### Verdict Relationships
- **One-to-One** to `Defendant`

### Report Relationships
- **Many-to-One** to `User` (informant, reviewer)
- **Many-to-One** to `Suspect` (optional)
- **Many-to-One** to `Case` (optional)
- **One-to-One** to `Reward`

### Reward Relationships
- **One-to-One** to `Report`

### Payment Relationships
- **One-to-One** to ‍‍‍‍`Suspect`

---

## Status Tables

### Complaint Status

| Status                    | Description                                   | Next Possible Status                    |
|---------------------------|-----------------------------------------------|-----------------------------------------|
| pending                   | Waiting for initial review                    | under_cadet_review                       |
| under_cadet_review        | Being reviewed by cadet                       | returned_to_complainant, closed, under_officer_review |
| returned_to_complainant   | Sent back to complainant for corrections      | under_cadet_review                       |
| under_officer_review      | Approved by cadet, waiting for officer review| under_cadet_review, case_created         |
| case_created              | Complaint case has been created               | closed                                   |
| closed                    | Final state                                   | -                                        |

### Case Status
| Status                   | Description                                                        | Next Possible Status                                         |
|---------------------------|--------------------------------------------------------------------|--------------------------------------------------------------|
| created                   | Case has been created but no assignments yet                        | under_captain_review                                         |
| under_captain_review      | Captain assigns sergeant and detective                               | investigation_by_detective                                   |
| investigation_by_detective| Detective investigates case, gathers evidence                        | suspect_assigned                                            |
| suspect_assigned          | Detective assigns suspect(s) to sergeant                             | investigation_by_detective (if rejected), interrogation_started (if approved) |
| interrogation_started     | Interrogations conducted by sergeant/detective                       | captain_review                                              |
| captain_review            | Captain reviews investigation and interrogations                     | police_chief_review (if critical crime), pre_trial_preparation (if not critical) |
| police_chief_review       | Chief reviews critical cases                                         | pre_trial_preparation                                       |
| pre_trial_preparation     | Case is prepared for trial                                           | trial_held                                                 |
| trial_held                | Trial is conducted                                                   | closed                                                     |
| closed                    | Case is fully closed                                                 | -                                                           |
### Suspect Status

| Status               | Description                                   | Next Possible Status                                |
|----------------------|-----------------------------------------------|----------------------------------------------------|
| identified           | Suspect identified                            | wanted                                             |
| wanted               | Suspect wanted                                | intense_wanted, arrested                           |
| intense_wanted       | High priority wanted                           | arrested                                           |
| arrested             | Suspect arrested, interrogation starts        | interrogation_acquitted, interrogation_accused    |
| interrogation_acquitted | Suspect acquitted during interrogation      | -                                                  |
| interrogation_accused | Suspect found guilty during interrogation    | pre_trial_acquitted, pre_trial_convicted          |
| pre_trial_acquitted  | Suspect acquitted before or during trial      | -                                                  |
| pre_trial_convicted  | Suspect convicted in trial                    | -                                                  |

### Interrogation Status

| Status                       | Description                                    | Next Possible Status                         |
|-------------------------------|-----------------------------------------------|---------------------------------------------|
| pending                       | Interrogation scheduled / waiting             | done                                        |
| done                          | Interrogation completed                        | captain_review_pending                       |
| captain_review_pending         | Waiting for captain’s approval                 | approved, chief_review_pending          |
| chief_review_pending    | Waiting for police chief’s approval (if needed)| approved             |
| approved                       | Interrogation results approved                 | -                                           |

### Report Status

| Status                  | Description                               | Next Possible Status             |
|-------------------------|-------------------------------------------|---------------------------------|
| pending_officer_review   | Waiting for officer’s approval            | pending_investigator_review     |
| pending_investigator_review | Waiting for investigator (کارگاه) approval | approved, rejected             |
| approved                | Report approved                            | -                               |
| rejected                | Report rejected                            | -                               |

---

## Models

### accounts.User

| Field Name  | Type      | Description |
|-------------|----------|-------------|
| id          | PK       | Unique identifier |
| username    | string   | Username |
| email       | string   | Email |
| password    | string   | Password |
| role_id     | FK       | → accounts.Role |
| is_active   | boolean  | Active status |
| date_joined | datetime | Registration timestamp |
| phone       | string   | -            |
| national_id | string   | -            |
| first_name  | string   | -            |
| last_name   | string   | -            |

**Notes:**
- Each user must have a role.
- `is_active` indicates whether the user is currently active.

**Relationships:**
- Many-to-One: `Role`
- One-to-Many: `Complaint`, `ComplaintCase`, `CrimeSceneCase`, `Evidence`, `Interrogation`, `Trial`, `Report`, `Suspect`

---

### accounts.Role

| Field Name | Type  | Description |
|------------|-------|-------------|
| id         | PK    | Unique identifier |
| name       | string| Role name |
| group_id   | OneToOne → Django Group | Permission group association |
| is_active   | boolean  | -     | true         |
| created_at  | datetime | -     | auto_now_add |
| updated_at  | datetime | -     | auto_now     |

**Notes:**
- Maps roles to Django Groups for permission management.

**Relationships:**
- One-to-Many: `User`

---

### complaints.Complaint

| Field Name          | Type       | Description |
|---------------------|-----------|-------------|
| id                  | PK        | Unique identifier |
| complainant_ids     | Many2Many | Users who filed the complaint |
| text                | text      | Complaint description |
| location            | string    | Incident location |
| occurred_at         | datetime  | Incident datetime |
| status              | string    | Current status (`pending`, `under_cadet_review`, `returned_to_complainant`, `under_officer_review`, `case_created`, `closed`) |
| review_count        | integer   | Number of reviews performed |
| assigned_cadet_id   | FK        | → User (Cadet reviewer) |
| assigned_officer_id | FK        | → User (Officer reviewer) |
| rejection_reasons   | array     | Optional array of rejection reasons |
| created_at          | datetime  | Creation timestamp |
| updated_at          | datetime  | Last update timestamp |

**Notes:**
- Status flow is strictly controlled; refer to status table for valid transitions.
- Each approved complaint creates a `ComplaintCase`.

**Relationships:**
- Many-to-Many: `User` (complainants)
- Many-to-One: `User` (assigned_cadet, assigned_officer)
- One-to-One: `ComplaintCase`

---

## cases.Case (Abstract)

| Field Name       | Type       | Description |
|------------------|-----------|-------------|
| id               | PK        | Unique identifier |
| title            | string    | Case title |
| description      | text      | Full description |
| status           | string    | investigation/resolved/closed |
| location         | string    | Incident location |
| occurred_at      | datetime  | Incident datetime |
| created_at       | datetime  | Creation timestamp |
| updated_at       | datetime  | Last update timestamp |
| detective_id     | FK        | → User (assigned by captain) |
| sergeant_id      | FK        | → User (assigned by captain) |
| captain_id       | FK        | → User |
| resolved_at      | datetime  | Optional resolution timestamp |
| complainant_ids  | Many2Many | Complainants involved |

**Notes:**
- Abstract class; no table created.
- Crime level and status are standardized across inherited cases.

**Relationships:**
- Many-to-Many: `User` (complainants)
- One-to-Many: `Evidence`
- One-to-One: `DetectiveBoard`
- One-to-Many: `Suspect`
- One-to-Many: `Interrogation`
- One-to-One: `Trial`

---

## cases.ComplaintCase (inherits Case)

| Field Name   | Type | Description |
|--------------|------|-------------|
| id           | PK   | Same as Case.id |
| complaint_id | FK   | → Complaint.id |

---

## cases.CrimeSceneCase (inherits Case)

| Field Name           | Type | Description |
|----------------------|------|-------------|
| id                   | PK   | Same as Case.id |
| reporting_officer_id | FK   | → User.id (officer reporting case) |
| witnesses            | json | Optional list of local witnesses |

**Relationships:**
- Many-to-One: `User` (reporting_officer)

---

## evidence.Evidence (Abstract)

| Field Name      | Type | Description |
|-----------------|------|-------------|
| id              | PK   | Unique identifier |
| case_id         | FK   | → Case.id |
| title           | string| Evidence title |
| description     | text | Optional description |
| evidence_type   | string| `testimony` / `biological` / `vehicle` / `identification` / `other` |
| recorded_by_id  | FK   | → User.id |
| created_at      | datetime | Timestamp |
| updated_at      | datetime | Timestamp |

**Notes:**
- Abstract class; specific evidence types inherit.
- All evidence linked to a single case and recorder.

**Relationships:**
- Many-to-One: `Case`
- Many-to-One: `User` (recorded_by, verified_by)
- One-to-One: specific evidence table

---

## evidence.Testimony (inherits Evidence)

| Field Name  | Type | Description |
|-------------|------|-------------|
| id          | PK   | Same as Evidence.id |
| witness_id  | FK   | → User.id |
| transcript  | text | Testimony transcript |
| media_files | json | Optional media files |

**Relationships:**
- Many-to-One: `User` (witness)

---

## evidence.Biological (inherits Evidence)

| Field Name        | Type | Description |
|-------------------|------|-------------|
| id                | PK   | Same as Evidence.id |
| sample_type       | string | `blood` / `hair` / `fingerprint` / `dna` / `other` |
| images            | json | Optional image URLs |
| dna_result        | text | DNA analysis |
| database_match_id | FK   | → User.id (optional match) |
| coroner_id        | FK   | → User.id |

**Relationships:**
- Many-to-One: `User` (database_match, coroner)

---

## evidence.Vehicle (inherits Evidence)

| Field Name | Type | Description |
|------------|------|-------------|
| id         | PK   | Same as Evidence.id |
| number     | string | License or chassis number |
| is_license | boolean | Indicates if license is valid |
| model      | string | Vehicle model |
| color      | string | Vehicle color |
| images     | json   | Optional images |

---

## evidence.Identification (inherits Evidence)

| Field Name      | Type | Description |
|-----------------|------|-------------|
| id              | PK   | Same as Evidence.id |
| owner_id        | FK   | → User.id |
| document_type   | string | `national_id` / `passport` / `driver_license` |
| key_values      | json   | Document fields as key-value pairs |

**Relationships:**
- Many-to-One: `User` (owner)

---

## evidence.OtherEvidence (inherits Evidence)

| Field Name | Type | Description |
|------------|------|-------------|
| id         | PK   | Same as Evidence.id |
| files      | json | List of file URLs |

---

## detective_board.DetectiveBoard

| Field Name | Type | Description |
|------------|------|-------------|
| id         | PK   | Unique identifier |
| case_id    | FK   | → Case.id |
| created_at | datetime | Timestamp |
| updated_at | datetime | Timestamp |

**Relationships:**
- One-to-One: `Case`
- One-to-Many: `BoardItem`

---

## detective_board.BoardItem

| Field Name   | Type | Description |
|--------------|------|-------------|
| id           | PK   | Unique identifier |
| board_id     | FK   | → DetectiveBoard.id |
| evidence_id  | FK   | → Evidence.id (optional) |
| note         | text | Optional note |
| position_x   | integer | X coordinate |
| position_y   | integer | Y coordinate |
| created_at   | datetime | Timestamp |
| updated_at   | datetime | Timestamp |

**Constraints:**
- If `evidence_id` is NULL, `note` must not be NULL.

**Relationships:**
- Many-to-One: `DetectiveBoard`
- Many-to-One: `Evidence` (optional)
- One-to-Many: `BoardConnection` (source/target)

---

## detective_board.BoardConnection

| Field Name   | Type | Description |
|--------------|------|-------------|
| id           | PK   | Unique identifier |
| from_item_id | FK   | → BoardItem.id |
| to_item_id   | FK   | → BoardItem.id |
| color        | string | Connection color |
| created_at   | datetime | Timestamp |

**Constraints:**
- No duplicate connections (`from_item_id`, `to_item_id`)  
- Cannot connect an item to itself  
- Both items must belong to the same board  
- Can add note field

---

## cases.Suspect

| Field Name    | Type | Description |
|---------------|------|-------------|
| id            | PK   | Unique identifier |
| case_id       | FK   | → Case.id |
| user_id       | FK   | → User.id |
| status        | string | `identified` / `wanted` / `intense_wanted` / `arrested` / `released` / `convicted` / `acquitted` |
| wanted_score  | integer | Computed wanted score |
| arrest_date   | datetime | Optional |
| release_date  | datetime | Optional |
| danger_level  | integer | 1-4 |
| notes         | text | Optional notes |
| created_at    | datetime | Timestamp |
| updated_at    | datetime | Timestamp |
| photo_url     | string | Optional |

**Constraints:**
- Unique per (`case_id`, `user_id`)  
- `wanted_score` ≥ 0  
- `danger_level` between 1-4  

---

## interrogations.Interrogation

| Field Name   | Type | Description |
|--------------|------|-------------|
| id           | PK   | Unique identifier |
| case_id      | FK   | → Case.id |
| suspect_id   | FK   | → Suspect.id |
| date         | datetime | Interrogation datetime |
| location     | string | Optional location |
| notes        | text | Optional notes |
| detective_score  |integer     | 1-10 (Detective's suspicion score) |
| sergeant_score    | integer  | 1-10 (Sergeant's suspicion score) |
| status            | string | - |
|result | string | `unknown`, `culprit`, `acquitted` |

**Relationships:**
- Many-to-One: `Case`
- Many-to-One: `Suspect`

---

## trials.Trial

| Field Name  | Type | Description |
|-------------|------|-------------|
| id          | PK   | Unique identifier |
| case_id     | FK   | → Case.id |
| judge_id    | FK   | → User.id |

**Relationships:**
- One-to-One: `Case`
- Many-to-One: `User` (judge)
- One-to-Many: `Defendant`

---

## trials.Defendant

| Field Name | Type | Description |
|------------|------|-------------|
| id         | PK   | Unique identifier |
| trial_id   | FK   | → Trial.id |
| suspect_id | FK   | → Suspect.id |
| court_date | datetime | -   | No       | -       | Court date         |

**Relationships:**
- Many-to-One: `Trial`
- Many-to-One: `Suspect`
- One-to-One: `Verdict`

---

## trials.Verdict

| Field Name        | Type      | Description |
|-------------------|-----------|-------------|
| id                | integer   | Unique identifier |
| defendant_id      | integer   | → Defendant.id (Unique) |
| result            | string    | `guilty` / `innocent` |
| text              | text      | - |
| crime_level       | integer   | (1-4)  according to the judge|
| issued_at         | datetime  | When verdict was issued |
| notes             | text      | Judge's notes |

**Relationships:**
- One-to-One: `Defendant`

---

## rewards.Report

| Field Name    | Type        | Description |
|---------------|------------|-------------|
| id            | PK         | Unique identifier |
| informant_id  | FK         | → User.id |
| reviewer_id   | FK         | → User.id (optional officer) |
| suspect_id    | FK         | → Suspect.id (optional) |
| case_id       | FK         | → Case.id (optional) |
| status        | ENUM       | → See `ReportStatus` table |
| info          | JSON       | Additional info about the report (details, evidence, comments) |

- This report can be converted into evidence by the detective

**Relationships:**
- Many-to-One: `User` (informant)
- Many-to-One: `User` (reviewer)
- One-to-One: `Reward`

---

## rewards.Reward

| Field Name   | Type      | Description |
|--------------|-----------|-------------|
| id           | integer   | Unique identifier |
| report_id    | integer   | → Report.id |
| amount       | integer   | Calculated reward amount |
| reward_code  | string    | Unique claim code |
| status       | ENUM      | `pending` / `paid` |
| paid_at      | datetime  | Timestamp when reward was paid |

**Relationships:**
- One-to-One: `Report`

---

## payments.Payment

| Field Name          | Type      | Description |
|---------------------|-----------|-------------|
| id                  | integer   | Unique identifier |
| suspect_id          | integer   | -                 |
| related_object_type | ENUM      | Model name: `reward` / `bail` / `fine` |
| amount              | integer   | Payment amount |
| status              | ENUM      | `pending` / `paid` / `failed` |
| gateway             | ENUM      | Payment gateway: `zarinpal` / `idpay` / `bitpay` (nullable) |
| authority           | string    | Gateway authority code (nullable) |
| paid_at             | datetime  | Payment timestamp (nullable) |
| callback_url        | string    | Return URL after payment |

**Relationships:**
- One-to-One: `Suspect`