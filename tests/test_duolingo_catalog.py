# Copyright 2026 Evan Montgomery-Recht
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
import unittest

from precalc_tutor import DUOLINGO_PATH, MAPPING_PATH
from precalc_tutor.catalog import load_duolingo, load_textbook
from precalc_tutor.mapping import load_mapping
from precalc_tutor.validate import validate_duolingo, validate_mapping
from tests.helpers import modified, write_temp_data


def _grade(doc, n):
  return next(g for g in doc["grades"] if g["grade"] == n)


class DuolingoCatalogTest(unittest.TestCase):
  @classmethod
  def setUpClass(cls):
    cls.course = load_duolingo()

  def test_required_fields(self):
    self.assertTrue(self.course.last_verified)
    self.assertTrue(self.course.platform)
    for u in self.course.units():
      self.assertTrue(u.id and u.name and u.order >= 1 and u.lane, u)
      if not self.course.lane(u.lane).pending:
        self.assertIsNotNone(u.number, u)

  def test_listing_date_is_kept_apart_from_the_app_check(self):
    self.assertTrue(self.course.source and self.course.listed)
    self.assertNotEqual(self.course.listed, self.course.last_verified)
    text = self.course.provenance()
    self.assertIn(f"from the {self.course.source} dated {self.course.listed}", text)
    self.assertIn(f"{self.course.last_verified_scope} was last checked in the app on {self.course.last_verified} ({self.course.platform})", text)
    self.assertIn("incomplete", self.course.incomplete_note())
    self.assertIn(f"Grade 7 is pending. {self.course.lane('g7').pending}", self.course.incomplete_note())

  def test_validator_needs_listing_and_its_date_together(self):
    for drop in ("listed", "source"):
      data = write_temp_data(duolingo=modified(DUOLINGO_PATH, lambda doc, k=drop: doc.pop(k)))
      errors = validate_duolingo(load_duolingo(data / "duolingo" / DUOLINGO_PATH.name))
      expected = ("duolingo: source names a listing but listed gives no date" if drop == "listed"
                  else "duolingo: listed is set but source does not name the listing")
      self.assertIn(expected, errors)

  def test_layout_as_written(self):
    for lane in self.course.lanes:
      if lane.kind == "topic" or lane.pending or lane.id in ("g2", "g3"):
        self.assertEqual((lane.groups, lane.direct_units), ((), len(lane.units)), lane.name)
      else:
        self.assertEqual(lane.direct_units, 0, lane.name)
        self.assertEqual(sum(n for _, n in lane.groups), len(lane.units), lane.name)
    self.assertEqual(len(self.course.lane("g8").groups), 11)

  def test_ids_unique_across_grades_and_topics(self):
    ids = [u.id for u in self.course.units()]
    self.assertEqual(len(ids), len(set(ids)))

  def test_counts_match_app_totals(self):
    for lane in self.course.lanes:
      if not lane.pending:
        self.assertEqual(len(lane.units), lane.unit_count, lane.name)
    grades = [l for l in self.course.lanes if l.kind == "grade"]
    topics = [l for l in self.course.lanes if l.kind == "topic"]
    self.assertEqual([l.rank for l in grades], list(range(2, 13)))
    self.assertEqual(sum(l.unit_count for l in grades), 721)
    self.assertEqual([l.name for l in topics],
                     ["Arithmetic 1", "Arithmetic 2", "Geometry", "Algebra", "Algebraic Graphing", "Statistics", "Calculus"])

  def test_grade_numbers_run_straight_through(self):
    g12 = self.course.lane("g12")
    self.assertEqual((g12.units[0].number, g12.units[-1].number), (646, 721))
    amp = next(u for u in g12.units if u.name == "Amplitude of sinusoidal functions")
    self.assertEqual((amp.id, amp.number, amp.group, amp.cite), ("u-g12-21", 670, "Trig functions", "Trig functions, unit 4 of 6"))
    self.assertEqual(self.course.unit("u-g2-03").cite, "unit 3 of 5")  # ungrouped: place in the whole grade
    self.assertEqual(self.course.lane("g8").units[0].number, 280)  # grade 7 holds 220-279 while pending

  def test_grade_7_is_pending_and_catalog_incomplete(self):
    g7 = self.course.lane("g7")
    self.assertTrue(g7.pending)
    self.assertEqual(g7.unit_count, 60)
    self.assertTrue(all(u.number is None and u.position is None and u.cite == "group pending" for u in g7.units))
    self.assertFalse(self.course.complete)
    self.assertIn("Grade 7", self.course.pending_note())

  def test_groups_open_in_app_order(self):
    g8 = self.course.lane("g8")
    groups = list(dict.fromkeys(u.group for u in g8.units))
    self.assertEqual(len(groups), 11)
    self.assertEqual(groups[-2:], ["Volume", "Angles and parallel lines"])
    self.assertEqual(self.course.lane("g2").units[0].group, "")

  def test_renamed_unit_keeps_its_id_and_removed_units_are_retired(self):
    self.assertEqual(self.course.unit("u-g9-11").name, "Solve one-variable inequalities")
    retired = {r.id for r in self.course.retired}
    self.assertIn("u-g4-46", retired)
    self.assertIsNone(self.course.unit("u-g4-46"))
    self.assertIsNone(self.course.lane("measurement"))

  def test_same_name_in_several_grades_is_distinct(self):
    hits = [u for u in self.course.units() if u.name == "Equivalent fractions"]
    self.assertGreaterEqual(len(hits), 3)
    self.assertEqual(len({u.id for u in hits}), len(hits))

  def test_validator_passes_on_real_data(self):
    self.assertEqual(validate_duolingo(self.course), [])

  def test_missing_name_reaches_validator(self):
    def mutate(doc):
      del doc["grades"][0]["units"][0]["name"]
    data = write_temp_data(duolingo=modified(DUOLINGO_PATH, mutate))
    errors = validate_duolingo(load_duolingo(data / "duolingo" / DUOLINGO_PATH.name))
    self.assertTrue(any("unit u-g2-01 in Grade 2 has no name" in e for e in errors), errors)

  def test_validator_reports_count_mismatch_and_bad_date(self):
    def mutate(doc):
      doc["last_verified"] = "yesterday"
      doc["grades"][0]["units"].pop()
    data = write_temp_data(duolingo=modified(DUOLINGO_PATH, mutate))
    errors = validate_duolingo(load_duolingo(data / "duolingo" / DUOLINGO_PATH.name))
    self.assertTrue(any("not an ISO date" in e for e in errors), errors)
    self.assertTrue(any("Grade 2 lists 4 units but unit_count is 5" in e for e in errors), errors)

  def test_validator_reports_number_gap_and_pending_in_complete_catalog(self):
    def mutate(doc):
      doc["complete"] = True
      _grade(doc, 12)["groups"][0]["units"][0]["number"] = 999
    data = write_temp_data(duolingo=modified(DUOLINGO_PATH, mutate))
    errors = validate_duolingo(load_duolingo(data / "duolingo" / DUOLINGO_PATH.name))
    self.assertIn("duolingo: Grade 7 is pending but the catalog is marked complete", errors)
    self.assertIn("duolingo: Grade 12 unit numbers are not 646..721 in sequence", errors)

  def test_validator_reports_malformed_layout(self):
    def mutate(doc):
      g4 = _grade(doc, 4)
      g4["units"] = g4["groups"].pop()["units"]  # a grade with groups and direct units
      del _grade(doc, 12)["groups"][4]["name"]  # Trig functions, unnamed
      g11 = _grade(doc, 11)
      g11["groups"][2]["name"] = g11["groups"][1]["name"]  # two groups with one name
      _grade(doc, 10)["groups"].append({"name": "Empty", "units": []})
      geo = next(t for t in doc["topics"] if t["name"] == "Geometry")
      geo["groups"] = [{"name": "Shapes", "units": geo.pop("units")}]  # topics have no groups
      g7 = _grade(doc, 7)
      g7["groups"] = [{"name": "Ratios", "units": g7.pop("units")}]  # pending grades have no groups
    data = write_temp_data(duolingo=modified(DUOLINGO_PATH, mutate))
    errors = validate_duolingo(load_duolingo(data / "duolingo" / DUOLINGO_PATH.name))
    g11 = load_duolingo().lane("g11").groups
    for expected in ("duolingo: Grade 4 lists units both in groups and directly",
                     "duolingo: group 5 of Grade 12 has no name",
                     f"duolingo: Grade 11 has 2 groups named {g11[1][0]!r}",
                     "duolingo: group Empty of Grade 10 has no units",
                     "duolingo: topic Geometry has groups, but topics list their units directly",
                     "duolingo: Grade 7 is pending but has groups; its units are listed without one until re-checked"):
      self.assertIn(expected, errors)

  def test_validator_reports_empty_id_and_numbered_pending_unit(self):
    def mutate(doc):
      doc["grades"][0]["units"][1]["id"] = ""
      _grade(doc, 7)["units"][0]["number"] = 220
    data = write_temp_data(duolingo=modified(DUOLINGO_PATH, mutate))
    errors = validate_duolingo(load_duolingo(data / "duolingo" / DUOLINGO_PATH.name))
    name = load_duolingo().lane("g2").units[1].name
    self.assertIn(f"duolingo: unit 2 ({name}) in Grade 2 has no id", errors)
    self.assertFalse(any("unit  in" in e for e in errors), errors)  # no message names the unit by its empty id
    g7_first = load_duolingo().lane("g7").units[0].id
    self.assertIn(f"duolingo: unit {g7_first} in Grade 7 has a number, but Grade 7 is pending", errors)

  def test_pending_lane_may_be_short_but_not_long(self):
    self.assertEqual(validate_duolingo(self.course), [])  # grade 7 keeps 53 of its 60 units
    def mutate(doc):
      g7 = _grade(doc, 7)
      g7["units"] += [{"id": f"u-g7-x{i}", "name": f"Extra {i}"} for i in range(8)]
      doc["listed"] = "soon"
    data = write_temp_data(duolingo=modified(DUOLINGO_PATH, mutate))
    errors = validate_duolingo(load_duolingo(data / "duolingo" / DUOLINGO_PATH.name))
    self.assertIn("duolingo: Grade 7 lists 61 units, more than its unit_count of 60", errors)
    self.assertIn("duolingo: listed 'soon' is not an ISO date", errors)

  def test_validator_rejects_reused_retired_id(self):
    def mutate(doc):
      doc["grades"][0]["units"][0]["id"] = "u-g2-05"
    data = write_temp_data(duolingo=modified(DUOLINGO_PATH, mutate))
    errors = validate_duolingo(load_duolingo(data / "duolingo" / DUOLINGO_PATH.name))
    self.assertIn("duolingo: retired id 'u-g2-05' is reused by a current unit", errors)

  def test_mapping_to_a_retired_unit_names_it(self):
    def mutate(doc):
      e = next(e for e in doc["sections"] if e["section"] == "4.1")
      e["units"][0]["unit"] = "u-g4-51"
    data = write_temp_data(mapping=modified(MAPPING_PATH, mutate))
    errors = validate_mapping(load_mapping(data / "mappings" / MAPPING_PATH.name), load_textbook(), self.course)
    self.assertIn("mapping: section 4.1 references retired unit 'u-g4-51' (Angle measures, Grade 4)", errors)


if __name__ == "__main__":
  unittest.main()
