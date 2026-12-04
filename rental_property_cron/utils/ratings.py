from collections import defaultdict
from collections.abc import Iterable
from decimal import ROUND_HALF_UP, Decimal

from rental_property_cron.models import Review


def group_scores(reviews: Iterable[Review]) -> dict[str, list[Decimal]]:
    scores: defaultdict[str, list[Decimal]] = defaultdict(list)
    for review in reviews:
        scores[review.property_id].append(review.review_score)
    return scores


def average_score(scores: list[Decimal]) -> Decimal | None:
    if not scores:
        return None
    return (sum(scores) / Decimal(len(scores))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
