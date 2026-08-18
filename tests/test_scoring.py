import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from leadgen.scoring.lead_scorer import LeadScorer
from leadgen.sources.base import RawCompany


def make_company(**overrides):
    base = dict(
        name="Muster Dachdecker GmbH",
        branche_key="dachdecker",
        branche_label="Dachdecker",
        city="München",
        bundesland="Bayern",
        address="Musterstr. 1, 80331 München",
        website=None,
        phone="089 1234567",
        email=None,
        source="test",
        source_id="test/1",
    )
    base.update(overrides)
    return RawCompany(**base)


def test_no_website_scores_high():
    scorer = LeadScorer()
    result = scorer.score(make_company(website=None), None)
    assert result.score >= 75, result.score


def test_score_bounded_0_100():
    scorer = LeadScorer()
    result = scorer.score(make_company(phone=None, email=None, address=None), None)
    assert 0 <= result.score <= 100, result.score


if __name__ == "__main__":
    test_no_website_scores_high()
    test_score_bounded_0_100()
    print("OK: test_scoring")
