"""How much does the choice of query entity change the answer?"""
import _setup  # noqa: F401

from bev_seasonality import config as C
from bev_seasonality import entity, trends as T


def main() -> None:
    d = T.build(write=False)
    cmp = entity.compare(d["panel"])
    cmp.to_csv(C.DATA_PROC / "entity_check.csv")

    out = ["ENTITY RESOLUTION", "=" * 78, "",
           "Trends can query a disambiguated Freebase topic or a plain search",
           "string. Platform, sample and estimator are identical across the two,",
           "so whatever differs is the entity. This is a researcher degree of",
           "freedom, and it is worth knowing how large it is.",
           "",
           cmp.round(4).to_string(), "",
           "READING IT", "-" * 78,
           "The effect is large where the brand name collides with a common word",
           "and small where the brand dominates its own name.",
           "",
           "  Celsius is the clear case. Queried as the drink topic it peaks in",
           "  June; queried as the plain word it peaks in December, because the",
           "  temperature unit is looked up when it is cold. Its January term",
           "  nearly doubles.",
           "",
           "  Monster shows it in the amplitude rather than the phase: the plain",
           "  term is several times more seasonal than the drink topic.",
           "",
           "  Red Bull barely moves as a keyword, because almost everyone typing",
           "  'red bull' means the drink. The broader Red Bull topic does shift,",
           "  moving the peak from May to March, which is where a Formula One",
           "  season start would put it.",
           "",
           "So entity choice is not a uniform hazard; it bites when the brand name",
           "is also an ordinary word. Every brand in the main analysis is queried",
           "as a topic for that reason, and the terms are listed with their",
           "query strings in data/raw/trends_terms.csv."]
    (C.RESULTS / "entity_check.txt").write_text("\n".join(out))
    print(cmp.round(3).to_string())


if __name__ == "__main__":
    main()
