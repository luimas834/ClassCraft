"""The hard rules every routine must obey, written as CP-SAT constraints.

One function per rule. H2, H6, H7 and H8 are not here: `domains.py` already
threw away the options that would break them, which is cheaper than a
constraint. A rule that is switched off is simply not added.
"""

from collections import defaultdict
from itertools import combinations

from ortools.sat.python import cp_model

from solver.domains import covered_periods
from solver.model import Variables
from solver.problem import Card, Problem, Settings, StudentClass


def add_hard_rules(
    model: cp_model.CpModel,
    variables: Variables,
    problem: Problem,
    settings: Settings | None = None,
) -> None:
    """Add every hard rule the model carries. A rule switched off is not added."""
    rules = problem.settings if settings is None else settings
    add_h1(model, variables, problem)
    add_h3(model, variables, problem)
    add_h4(model, variables, problem)
    add_h5(model, variables, problem)
    if rules.h9:
        add_h9(model, variables, problem)


def add_h1(model: cp_model.CpModel, variables: Variables, problem: Problem) -> None:
    """H1: every card is placed exactly once."""
    for card in problem.cards:
        model.add_exactly_one(
            variables.y[(card.id, day, period)] for day, period in variables.starts[card.id]
        )


def add_h3(model: cp_model.CpModel, variables: Variables, problem: Problem) -> None:
    """H3: a teacher takes one lesson at a time."""
    busy: dict[tuple, list[cp_model.IntVar]] = defaultdict(list)
    for card in problem.cards:
        for day, start in variables.starts[card.id]:
            slot = variables.y[(card.id, day, start)]
            for week in card.weeks:
                for period in covered_periods(card, start):
                    for teacher in card.teachers:
                        busy[(teacher, week, day, period)].append(slot)
    _at_most_one_per_bucket(model, busy)


def add_h4(model: cp_model.CpModel, variables: Variables, problem: Problem) -> None:
    """H4: a room holds one lesson at a time."""
    cards = {card.id: card for card in problem.cards}
    busy: dict[tuple, list[cp_model.IntVar]] = defaultdict(list)
    for (card_id, day, start, room), variable in variables.x.items():
        card = cards[card_id]
        for week in card.weeks:
            for period in covered_periods(card, start):
                busy[(room, week, day, period)].append(variable)
    _at_most_one_per_bucket(model, busy)


def add_h5(model: cp_model.CpModel, variables: Variables, problem: Problem) -> None:
    """H5: a student group attends one lesson at a time."""
    cards = {card.id: card for card in problem.cards}
    for student_class in problem.classes:
        whole, by_group = _cards_of_class(problem, student_class.id)
        for together in _sets_that_clash(student_class, whole, by_group):
            _at_most_one_per_bucket(model, _busy_slots(variables, cards, together))


def add_h9(model: cp_model.CpModel, variables: Variables, problem: Problem) -> None:
    """H9: the same course is not held twice on one day for the same audience."""
    series: dict[tuple, list[str]] = defaultdict(list)
    for card in problem.cards:
        if card.allow_same_day:
            continue
        series[(card.course, _audience_key(card))].append(card.id)

    for card_ids in series.values():
        if len(card_ids) < 2:
            continue
        _at_most_one_per_bucket(model, _busy_days(variables, card_ids))


def _audience_key(card: Card) -> tuple[tuple[str, str], ...]:
    """The audiences of a card in a fixed order, so two cards can be compared."""
    return tuple(
        sorted((audience.class_id, audience.group_id or "") for audience in card.audiences)
    )


def _busy_days(variables: Variables, card_ids: list[str]) -> dict[tuple, list[cp_model.IntVar]]:
    """On which day each of these cards would be held, whatever the period."""
    busy: dict[tuple, list[cp_model.IntVar]] = defaultdict(list)
    for card_id in card_ids:
        for day, period in variables.starts[card_id]:
            busy[(day,)].append(variables.y[(card_id, day, period)])
    return busy


def _cards_of_class(
    problem: Problem,
    class_id: str,
) -> tuple[list[str], dict[str, list[str]]]:
    """The cards of one class: the whole-class ones, and the ones of each group."""
    whole: list[str] = []
    by_group: dict[str, list[str]] = defaultdict(list)
    for card in problem.cards:
        for audience in card.audiences:
            if audience.class_id != class_id:
                continue
            if audience.group_id is None:
                whole.append(card.id)
            else:
                by_group[audience.group_id].append(card.id)
    return whole, by_group


def _sets_that_clash(
    student_class: StudentClass,
    whole: list[str],
    by_group: dict[str, list[str]],
) -> list[frozenset[str]]:
    """Sets of cards in which every pair clashes, so at most one may be busy.

    Two lessons of one class clash unless they belong to two groups of the same
    division: those groups are taught side by side on purpose. Every clashing
    pair sits inside at least one of these sets, so "at most one per set" says
    the same thing as "no clashing pair", with far fewer constraints.
    """
    base = frozenset(whole)
    sets = {base}
    for card_ids in by_group.values():
        sets.add(base | frozenset(card_ids))

    division_of = {
        group.id: division.id
        for division in student_class.divisions
        for group in division.groups
    }
    for first, second in combinations(sorted(by_group), 2):
        left = division_of.get(first)
        if left is not None and left == division_of.get(second):
            continue
        sets.add(base | frozenset(by_group[first]) | frozenset(by_group[second]))

    return [card_ids for card_ids in sets if len(card_ids) > 1]


def _busy_slots(
    variables: Variables,
    cards: dict[str, Card],
    card_ids: frozenset[str],
) -> dict[tuple, list[cp_model.IntVar]]:
    """Which of these cards is busy in which week, on which day, in which period."""
    busy: dict[tuple, list[cp_model.IntVar]] = defaultdict(list)
    for card_id in card_ids:
        card = cards[card_id]
        for day, start in variables.starts[card_id]:
            slot = variables.y[(card_id, day, start)]
            for week in card.weeks:
                for period in covered_periods(card, start):
                    busy[(week, day, period)].append(slot)
    return busy


def _at_most_one_per_bucket(
    model: cp_model.CpModel,
    busy: dict[tuple, list[cp_model.IntVar]],
) -> None:
    """At most one of the cards collected in a bucket may be true.

    A bucket is a week, a day and a period for the clash rules, and a day alone
    for H9. A bucket with one variable needs no constraint, because H1 already
    places every card exactly once.
    """
    for bucket in busy.values():
        if len(bucket) > 1:
            model.add_at_most_one(bucket)
