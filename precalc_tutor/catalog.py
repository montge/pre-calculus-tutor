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
"""Load the textbook and Duolingo catalogs."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

from . import DUOLINGO_PATH, TEXTBOOK_PATH


@dataclass(frozen=True)
class Section:
  id: str
  title: str
  page: str
  chapter: str  # chapter number as a string, or appendix letter


@dataclass(frozen=True)
class Chapter:
  id: str  # "1".."12" or "A", "B"
  title: str
  page: str
  sections: tuple[Section, ...]
  is_appendix: bool = False
  end_matter: tuple[tuple[str, str], ...] = ()  # (title, page): summary, review exercises, chapter test, ...


@dataclass(frozen=True)
class Textbook:
  id: str
  title: str
  edition: int
  author: str
  publisher: str
  year: int | None
  isbn: str | None
  edition_note: str
  verified: dict[str, bool]
  chapters: tuple[Chapter, ...]  # numbered chapters then appendices, book order

  def sections(self) -> list[Section]:
    return [s for c in self.chapters for s in c.sections]

  def section(self, section_id: str) -> Section | None:
    for s in self.sections():
      if s.id == section_id:
        return s
    return None

  def citation(self) -> str:
    year = str(self.year) if self.year is not None else "n.d."
    note = f" ({self.edition_note})" if self.edition_note else ""
    isbn = f" ISBN {self.isbn}." if self.isbn else ""
    return f"{self.author}. {self.title}, {_ordinal(self.edition)} ed.{note} {self.publisher}, {year}.{isbn}"


def _ordinal(n: int) -> str:
  suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
  return f"{n}{suffix}"


def load_textbook(path: Path = TEXTBOOK_PATH) -> Textbook:
  raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
  chapters: list[Chapter] = []
  for ch in raw.get("chapters", []):
    cid = str(ch["number"])
    chapters.append(Chapter(
      id=cid, title=ch["title"], page=str(ch["page"]),
      sections=tuple(Section(id=str(s["id"]), title=s["title"], page=str(s["page"]), chapter=cid) for s in ch["sections"]),
      end_matter=tuple((str(m["title"]), str(m["page"])) for m in (ch.get("end_matter") or [])),
    ))
  for ap in raw.get("appendices", []):
    cid = str(ap["id"])
    chapters.append(Chapter(
      id=cid, title=ap["title"], page=str(ap["page"]), is_appendix=True,
      sections=tuple(Section(id=str(s["id"]), title=s["title"], page=str(s["page"]), chapter=cid) for s in ap["sections"]),
    ))
  return Textbook(
    id=raw["id"], title=raw["title"], edition=int(raw["edition"]), author=raw["author"],
    publisher=raw["publisher"], year=raw.get("year"), isbn=str(raw["isbn"]) if raw.get("isbn") else None,
    edition_note=str(raw.get("edition_note") or ""),
    verified=dict(raw.get("verified", {})), chapters=tuple(chapters),
  )


@dataclass(frozen=True)
class Unit:
  id: str
  name: str
  order: int  # position in its grade or topic path, from 1
  lane: str  # lane id: "g9" for grade 9, or the topic id
  number: int | None = None  # the course listing's unit number, used for order and checks; the app does not show it
  group: str = ""  # the named group inside a grade ("" for topics and ungrouped grades)
  position: int | None = None  # place in its group (or in its lane when ungrouped), from 1; None while pending
  of: int | None = None  # how many units that group (or lane) holds
  description: str = ""

  @property
  def label(self) -> str:
    """The unit's place as the app shows it: "unit 4 of 6", or "group pending" while its grade is unconfirmed."""
    return f"unit {self.position} of {self.of}" if self.position is not None else "group pending"

  @property
  def cite(self) -> str:
    """Group and place, which is how to find the unit under its grade in the app: "Trig functions, unit 4 of 6"."""
    return f"{self.group}, {self.label}" if self.group else self.label


@dataclass(frozen=True)
class Lane:
  """A grade or a topic: one ordered path of units in the app."""
  id: str
  name: str  # "Grade 9" or the topic name
  kind: str  # "grade" or "topic"
  rank: int  # sort key: grades by number, then topics in app order
  unit_count: int
  units: tuple[Unit, ...]
  pending: str = ""  # why this lane's units are not yet confirmed against the current course
  groups: tuple[tuple[str, int], ...] = ()  # each group as written in the catalog: (name, number of units)
  direct_units: int = 0  # units listed directly under the lane rather than in a group


@dataclass(frozen=True)
class RetiredUnit:
  """A unit the app no longer shows; its id stays reserved."""
  id: str
  name: str
  lane_name: str
  last_seen: str


@dataclass(frozen=True)
class Duolingo:
  id: str
  title: str
  last_verified: str  # date the inventory was last checked in the app
  platform: str  # the app it was checked on
  complete: bool
  lanes: tuple[Lane, ...]
  source: str = ""  # the published listing the unit names, groups and order were transcribed from, if any
  listed: str = ""  # that listing's date; a listing date is not an app check
  last_verified_scope: str = ""  # what the last app check covered, when it was not the whole inventory
  retired: tuple[RetiredUnit, ...] = ()
  _units: dict[str, Unit] = field(default_factory=dict, compare=False, repr=False)

  def units(self) -> list[Unit]:
    return [u for lane in self.lanes for u in lane.units]

  def unit(self, unit_id: str) -> Unit | None:
    return self._units.get(unit_id)

  def provenance(self) -> str:
    """One or two sentences: where the unit names come from, and what was last checked in the app, and when."""
    check = f"{self.last_verified_scope or 'the inventory'} was last checked in the app on {self.last_verified} ({self.platform})"
    if self.source:
      dated = f" dated {self.listed}" if self.listed else ""
      return f"Unit names, groups, and order are from the {self.source}{dated}, and {check}."
    return f"{check[0].upper()}{check[1:]}."

  def incomplete_note(self) -> str:
    """A warning for every output when the inventory is incomplete, naming any pending lanes; "" when complete."""
    if self.complete:
      return ""
    return " ".join(filter(None, ["The Duolingo inventory is incomplete, so some units may be missing.", self.pending_note()]))

  def pending_note(self) -> str:
    """For each lane whose units are not yet confirmed, its name and the catalog's reason; "" when none are."""
    return " ".join(f"{lane.name} is pending. {lane.pending}" for lane in self.lanes if lane.pending)

  def lane(self, lane_id: str) -> Lane | None:
    for lane in self.lanes:
      if lane.id == lane_id:
        return lane
    return None


def _load_units(raw_lane: dict, lane_id: str) -> tuple[Unit, ...]:
  """A lane's units in path order: its groups' units, then any units listed directly under the lane.

  A lane should have groups or a direct unit list, not both; validation reports a lane with both. Each unit
  records its place in its group (or in the lane when it has no group); a pending lane's units get none.
  """
  blocks = [(str(grp.get("name") or ""), list(grp.get("units") or [])) for grp in (raw_lane.get("groups") or [])]
  if raw_lane.get("units"):
    blocks.append(("", list(raw_lane["units"])))
  pending = bool(raw_lane.get("pending"))
  units: list[Unit] = []
  for group, members in blocks:
    for pos, u in enumerate(members, start=1):
      units.append(Unit(
        id=str(u.get("id") or ""), name=str(u.get("name") or ""), order=len(units) + 1, lane=lane_id,
        number=int(u["number"]) if u.get("number") is not None else None, group=group,
        position=None if pending else pos, of=None if pending else len(members),
        description=str(u.get("description") or "")))
  return tuple(units)


def _shape(raw_lane: dict) -> dict:
  """The lane's layout as written, kept so validation can check it: its groups and its directly listed units."""
  return {"groups": tuple((str(grp.get("name") or ""), len(grp.get("units") or [])) for grp in (raw_lane.get("groups") or [])),
          "direct_units": len(raw_lane.get("units") or [])}


def load_duolingo(path: Path = DUOLINGO_PATH) -> Duolingo:
  raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
  lanes: list[Lane] = []
  for g in raw.get("grades", []):
    lid = f"g{g['grade']}"
    lanes.append(Lane(id=lid, name=f"Grade {g['grade']}", kind="grade", rank=int(g["grade"]),
                      unit_count=int(g["unit_count"]), units=_load_units(g, lid), pending=str(g.get("pending") or ""), **_shape(g)))
  for i, t in enumerate(raw.get("topics", [])):
    lid = str(t["id"])
    lanes.append(Lane(id=lid, name=str(t["name"]), kind="topic", rank=1000 + i,
                      unit_count=int(t["unit_count"]), units=_load_units(t, lid), pending=str(t.get("pending") or ""), **_shape(t)))
  retired = tuple(RetiredUnit(id=str(r["id"]), name=str(r.get("name") or ""), lane_name=str(r.get("from") or ""),
                              last_seen=str(r.get("last_seen") or "")) for r in (raw.get("retired") or []))
  index = {u.id: u for lane in lanes for u in lane.units}
  return Duolingo(
    id=raw["id"], title=raw["title"], last_verified=str(raw["last_verified"]), platform=str(raw["platform"]),
    complete=bool(raw.get("complete", False)), lanes=tuple(lanes), source=str(raw.get("source") or ""),
    listed=str(raw.get("listed") or ""), last_verified_scope=str(raw.get("last_verified_scope") or ""),
    retired=retired, _units=index,
  )
