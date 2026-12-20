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
"""Integrity checks across the three data files. Every check returns all errors it finds."""

from __future__ import annotations

import datetime as _dt
import re
from collections import Counter
from pathlib import Path

from . import DATA_DIR
from .catalog import Duolingo, Lane, Textbook
from .mapping import RATINGS, Mapping

IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".heic", ".bmp", ".tif", ".tiff", ".pdf"}


def validate_textbook(book: Textbook) -> list[str]:
  errors: list[str] = []
  for ch in book.chapters:  # ids name output files such as chapter-<id>.tex
    if not re.fullmatch(r"[A-Z]" if ch.is_appendix else r"[1-9][0-9]?", ch.id):
      kind = "appendix" if ch.is_appendix else "chapter"
      errors.append(f"textbook: {kind} id {ch.id!r} is not a {'capital letter' if ch.is_appendix else 'chapter number'}")
  ids = [s.id for s in book.sections()]
  for sid, n in Counter(ids).items():
    if n > 1:
      errors.append(f"textbook: section id {sid!r} appears {n} times")
  for s in book.sections():
    if not s.title:
      errors.append(f"textbook: section {s.id} has no title")
    if not s.page:
      errors.append(f"textbook: section {s.id} has no page")
  return errors


def validate_duolingo(course: Duolingo) -> list[str]:
  errors: list[str] = []
  dates = [("last_verified", course.last_verified)] + ([("listed", course.listed)] if course.listed else [])
  for field, value in dates:
    try:
      _dt.date.fromisoformat(value)
    except ValueError:
      errors.append(f"duolingo: {field} {value!r} is not an ISO date")
  if course.listed and not course.source:
    errors.append("duolingo: listed is set but source does not name the listing")
  if course.source and not course.listed:
    errors.append("duolingo: source names a listing but listed gives no date")
  if not course.platform:
    errors.append("duolingo: platform is missing")
  ids = [u.id for u in course.units()]
  for uid, n in Counter(ids).items():
    if n > 1:
      errors.append(f"duolingo: unit id {uid!r} appears {n} times")
  next_grade_number = 1  # grade units are numbered straight through the grades
  for lane in course.lanes:
    errors += _lane_shape_errors(lane)
    if lane.pending and course.complete:
      errors.append(f"duolingo: {lane.name} is pending but the catalog is marked complete")
    if len(lane.units) != lane.unit_count and not lane.pending:
      errors.append(f"duolingo: {lane.name} lists {len(lane.units)} units but unit_count is {lane.unit_count}")
    if lane.pending and len(lane.units) > lane.unit_count:
      errors.append(f"duolingo: {lane.name} lists {len(lane.units)} units, more than its unit_count of {lane.unit_count}")
    for i, u in enumerate(lane.units, 1):
      who = u.id or f"{i} ({u.name or 'no name'})"  # an id-less unit is named by its place and name
      if not u.id:
        errors.append(f"duolingo: unit {who} in {lane.name} has no id")
      if not u.name:
        errors.append(f"duolingo: unit {who} in {lane.name} has no name")
      if u.number is None and not lane.pending:
        errors.append(f"duolingo: unit {who} in {lane.name} has no number")
      if u.number is not None and lane.pending:
        errors.append(f"duolingo: unit {who} in {lane.name} has a number, but {lane.name} is pending")
    numbers = [u.number for u in lane.units if u.number is not None]
    first = next_grade_number if lane.kind == "grade" else 1
    if numbers and numbers != list(range(first, first + len(numbers))):
      errors.append(f"duolingo: {lane.name} unit numbers are not {first}..{first + len(numbers) - 1} in sequence")
    if lane.kind == "grade":
      next_grade_number = first + lane.unit_count
  retired_ids = [r.id for r in course.retired]
  for rid, n in Counter(retired_ids).items():
    if n > 1:
      errors.append(f"duolingo: retired id {rid!r} is listed {n} times")
  for rid in set(retired_ids) & set(ids):
    errors.append(f"duolingo: retired id {rid!r} is reused by a current unit")
  return errors


def _lane_shape_errors(lane: Lane) -> list[str]:
  """A grade lists its units in named groups or directly, never both; topics and pending lanes have no groups."""
  errors: list[str] = []
  if not lane.groups:
    return errors
  if lane.kind == "topic":
    errors.append(f"duolingo: topic {lane.name} has groups, but topics list their units directly")
  if lane.pending:
    errors.append(f"duolingo: {lane.name} is pending but has groups; its units are listed without one until re-checked")
  if lane.direct_units:
    errors.append(f"duolingo: {lane.name} lists units both in groups and directly")
  for i, (name, size) in enumerate(lane.groups, 1):
    if not name:
      errors.append(f"duolingo: group {i} of {lane.name} has no name")
    if size == 0:
      errors.append(f"duolingo: group {name or i} of {lane.name} has no units")
  for name, n in Counter(name for name, _ in lane.groups if name).items():
    if n > 1:
      errors.append(f"duolingo: {lane.name} has {n} groups named {name!r}")
  return errors


def validate_mapping(mapping: Mapping, book: Textbook, course: Duolingo) -> list[str]:
  errors: list[str] = []
  if mapping.textbook != book.id:
    errors.append(f"mapping: textbook {mapping.textbook!r} does not match catalog {book.id!r}")
  if mapping.duolingo != course.id:
    errors.append(f"mapping: duolingo {mapping.duolingo!r} does not match catalog {course.id!r}")
  book_ids = [s.id for s in book.sections()]
  entry_ids = [e.section for e in mapping.entries]
  for sid, n in Counter(entry_ids).items():
    if n > 1:
      errors.append(f"mapping: section {sid} has {n} entries")
  for sid in book_ids:
    if sid not in entry_ids:
      errors.append(f"mapping: section {sid} has no entry")
  for sid in entry_ids:
    if sid not in book_ids:
      errors.append(f"mapping: entry {sid} is not a section in the textbook catalog")
  for e in mapping.entries:
    seen: set[str] = set()
    for u in e.units:
      if course.unit(u.unit) is None:
        gone = next((r for r in course.retired if r.id == u.unit), None)
        if gone is not None:
          errors.append(f"mapping: section {e.section} references retired unit {u.unit!r} ({gone.name}, {gone.lane_name})")
        else:
          errors.append(f"mapping: section {e.section} references unknown unit {u.unit!r}")
      if u.rating not in RATINGS:
        errors.append(f"mapping: section {e.section} unit {u.unit} has invalid rating {u.rating!r}")
      if not u.note.strip():
        errors.append(f"mapping: section {e.section} unit {u.unit} has no coverage note")
      if u.unit in seen:
        errors.append(f"mapping: section {e.section} lists unit {u.unit} twice")
      seen.add(u.unit)
    for i, g in enumerate(e.gaps, 1):
      if not g.strip():
        errors.append(f"mapping: section {e.section} gap {i} is empty")
    if not e.units and e.reviewed and not e.gaps:
      errors.append(f"mapping: section {e.section} is reviewed with no units but lists no gaps")
  chapter_ids = {c.id for c in book.chapters}
  for cid in mapping.chapter_summaries:
    if cid not in chapter_ids:
      errors.append(f"mapping: chapter summary for unknown chapter {cid!r}")
  return errors


def validate_data_dir(data_dir: Path = DATA_DIR) -> list[str]:
  """No images or scans anywhere under data/."""
  errors: list[str] = []
  for p in sorted(Path(data_dir).rglob("*")):
    if p.is_file() and p.suffix.lower() in IMAGE_SUFFIXES:
      errors.append(f"data: image or scan file not allowed: {p.relative_to(data_dir)}")
  return errors


def validate(book: Textbook, course: Duolingo, mapping: Mapping, data_dir: Path = DATA_DIR) -> list[str]:
  return (validate_textbook(book) + validate_duolingo(course)
          + validate_mapping(mapping, book, course) + validate_data_dir(data_dir))
