# Spec Delta

## Purpose

Holds the inventory of Duolingo Math units as two hierarchies, grades and topics, each in the order the app presents them, so mappings can reference a unit by a stable identifier, outputs can lay units out in per-grade lanes, and readers can tell how current the inventory is.

## ADDED Requirements

### Requirement: Inventory mirrors the app's two views in app order
The Duolingo catalog SHALL record every grade from the app's Grades view and every topic from its Topics view, each containing its units in the order the app's path presents them, with the unit total the app displays for that grade or topic. Where a grade divides its path into named groups, the catalog SHALL record the groups in order with their units under them. A grade SHALL list its units either in groups or directly, never both; every group SHALL have a name unique within its grade and at least one unit; topics, and grades whose units are pending, SHALL list their units directly. Units are the finest named grain the app exposes: the nodes inside a unit are unnamed practice steps and are not recorded.

#### Scenario: Order is preserved
- **WHEN** grade 10's path shows "Intro to the sine ratio" before "Sine of 30"
- **THEN** the catalog lists them in that order under grade 10's "Trig ratios" group and each carries its unit number

#### Scenario: Groups are recorded
- **WHEN** grade 12's path shows a "Trig functions" group of six units, from "Intro to trig functions" to "Relate sine and cosine"
- **THEN** the catalog lists that group, in path order among grade 12's groups, with those six units under it in the same order

#### Scenario: Malformed layout is rejected
- **WHEN** a grade lists units both in groups and directly, a group has no name or no units, two groups in one grade share a name, or a topic or pending grade has groups
- **THEN** validation fails and names the grade or topic

#### Scenario: Count matches the app
- **WHEN** the app shows a confirmed grade or topic with N units
- **THEN** the catalog records N as that grade's or topic's unit total, and validation fails if the number of unit entries differs from it: a confirmed grade 2 with four entries against a total of five fails

#### Scenario: Pending lane may be short
- **WHEN** a pending grade in an incomplete catalog keeps 53 entries against a total of 60
- **THEN** validation passes; it fails if a pending grade has more entries than its total

### Requirement: Unit entries record name and grouping
Each unit SHALL have a unique identifier, the unit name exactly as shown in the app (including the app's own spellings), the grade or topic it appears under, the group it sits in when its grade has groups, and its unit number in the course listing (grade units are numbered straight through the grades; each topic numbers its own units from 1; none while its grade or topic is pending), and MAY have a one-sentence description of what the unit practices. The app shows a grade, group, and unit hierarchy rather than these numbers, so outputs SHALL cite a unit the way the app shows it: its grade or topic, its group, and its place in the group (or in the whole grade or topic when it has no groups).

#### Scenario: Unit is cited as the app shows it
- **WHEN** an output names grade 12's "Amplitude of sinusoidal functions"
- **THEN** it cites it as Grade 12, Trig functions, unit 4 of 6, not by the listing's number 670

#### Scenario: Unit entry is complete
- **WHEN** a unit entry is loaded
- **THEN** it has a non-empty identifier, name, and parent grade or topic, and a unit number unless its grade or topic is pending; validation reports any unit missing one of these, any number on a pending unit, and any break in the numbering

#### Scenario: Same name in two grades
- **WHEN** "Equivalent fractions" appears in grades 3, 4, and 5
- **THEN** each is a distinct unit with its own identifier and a mapping can reference any one of them unambiguously

### Requirement: Inventory is transcribed, never scraped or stored as images
Unit names SHALL be transcribed as text, either from the app as a person observes it (including from screenshots the person shares while working) or from a published unit listing the person points to, and the repository MUST NOT contain Duolingo screenshots, exercises, or other app content beyond the names, grouping, numbers, and order. The catalog SHALL name a listing it was taken from.

#### Scenario: Screenshot is rejected
- **WHEN** a contributor attempts to add an app screenshot under `data/`
- **THEN** validation fails and the file is not accepted

### Requirement: Inventory records its provenance
The Duolingo catalog SHALL record the date it was last checked against the app and the platform it was observed on, because unit names and groupings change between app releases, and SHALL say what that check covered when it was not the whole inventory. When units are transcribed from a published listing, the catalog SHALL name the listing and record its date separately, and validation SHALL fail if either is given without the other; a listing's date does not count as a check against the app and MUST NOT be recorded as the last-verified date. A pending grade or topic's reason SHALL say where its units came from.

#### Scenario: Provenance appears in output
- **WHEN** any output (mapping index, spreadsheet, study guide) is generated
- **THEN** it states the date the inventory was last verified in the app and what that check covered and, when the units came from a listing, names the listing and its date, and names each pending grade or topic with its reason

#### Scenario: Listing date is not an app check
- **WHEN** the units are taken from a listing dated 2026-11-27 and the owner confirms only the grade, group, and unit layout in the app on 2026-12-05
- **THEN** the catalog records 2026-12-05 as the last-verified date, the layout as what that check covered, and 2026-11-27 as the listing's date

### Requirement: Inventory may be partial
The catalog SHALL allow a `complete: false` flag so that a partial inventory can be used while grades or topics are still being collected, and every generated output SHALL warn readers when the inventory is incomplete. A grade or topic whose units are not yet confirmed against the current course SHALL be marked pending with the reason; its units keep their identifiers, carry no number or group, and are cited as "group pending", and a pending grade or topic is allowed only while the catalog is marked incomplete.

#### Scenario: Partial inventory
- **WHEN** the catalog is marked incomplete
- **THEN** validation passes and the mapping index shows an incomplete-inventory notice at the top

#### Scenario: Pending grade
- **WHEN** a listing omits grade 7 but gives its unit total
- **THEN** grade 7 keeps its previously transcribed units marked pending, its unit total is the listing's, the numbering of later grades still checks out, and every output names grade 7 as pending

### Requirement: Identifiers survive course changes
When the app renames, adds, or removes units, a renamed unit SHALL keep its identifier, a new unit SHALL take the next unused identifier in its grade or topic, and a removed unit's identifier SHALL move to a retired list and never be reused. A mapping that references a retired unit SHALL fail validation with the unit's name.

#### Scenario: Renamed unit
- **WHEN** the app corrects "Solve one-variable inequaltiies" to "Solve one-variable inequalities"
- **THEN** the unit keeps id `u-g9-11` and mappings that reference it need no change

#### Scenario: Removed unit still mapped
- **WHEN** the app drops grade 4 "Angle measures" and section 4.1 still references it
- **THEN** validation reports that section 4.1 references retired unit `u-g4-51` (Angle measures, Grade 4)
