"""Local single-user research service. There is no connection to the target."""

from functools import lru_cache
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

from lab.behavior.replay import (
    CANDIDATES,
    conditional,
    experiment,
    fixtures,
    guest,
    sample,
)
from lab.current.api import lifecycle, router
from lab.current.sync import Sync
from lab.football.data import ROOT
from lab.markets.api import market_router
from lab.markets.secondary import Odds

from .archive import Archive
from .storage import Shortlist, database

Model = Literal[
    "Regression", "Poisson", "Dixon-Coles", "Elo", "Boosting", "Venue", "Neutral"
]
Key = Annotated[str, Field(pattern="^[0-9a-f]{16}$")]
P = Annotated[float, Field(ge=0, le=1, allow_inf_nan=False)]


class Request(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Note(Request):
    note: str = Field(default="", max_length=280)


class Batch(Request):
    ids: list[Key] = Field(min_length=1, max_length=30)
    model: Model = "Regression"


class Example(Request):
    home: float = Field(ge=0, le=6, allow_inf_nan=False)
    away: float = Field(ge=0, le=6, allow_inf_nan=False)


class Forecast(BaseModel):
    p: tuple[P, P, P]
    xg: tuple[float, float] | None = None
    btts: P | None = None

    @model_validator(mode="after")
    def normalized(self):
        if abs(sum(self.p) - 1) > 1e-9:
            raise ValueError("Invalid probability mass")
        return self


class Snapshot(BaseModel):
    id: Key
    home: str
    away: str
    league: str
    season: str
    version: str
    kickoff: AwareDatetime
    as_of: AwareDatetime
    latest_available: AwareDatetime
    fit_at: AwareDatetime
    source: str
    forecasts: dict[str, Forecast]
    prior_n: int
    club_games: tuple[int, int]
    relative_strength: tuple[float, float, float, float]


class Analysis(BaseModel):
    schema_version: Literal["1.0"]
    snapshot: Snapshot
    teams: list[dict]
    model: Model
    matrix: list[list[P]]
    outside: P
    actual: tuple[int, int]
    markets: dict[str, P]

    @model_validator(mode="after")
    def consistent(self):
        r = self.snapshot
        if not max(r.latest_available, r.fit_at) < r.as_of < r.kickoff:
            raise ValueError("Invalid clock")
        if (
            len(self.matrix) != 7
            or any(len(x) != 7 for x in self.matrix)
            or abs(sum(map(sum, self.matrix)) + self.outside - 1) > 1e-9
        ):
            raise ValueError("Incorrect matrix")
        for i, key in enumerate(["home", "draw", "away"]):
            if abs(self.markets[key] - r.forecasts[self.model].p[i]) > 1e-9:
                raise ValueError("Forecast drift")
        return self


@lru_cache
def archive():
    return Archive()


def create_app(engine=None, service=None, odds=None):
    saved = Shortlist(engine if engine is not None else database())
    current = service or Sync(saved.engine)
    app = FastAPI(title="Touchline Lab", version="1.2", lifespan=lifecycle(current))
    secondary = odds or Odds(current.db, clock=current.clock)
    app.include_router(router(current, secondary))
    app.include_router(market_router(current, secondary))

    def require(key):
        if key not in archive().rows:
            raise HTTPException(404, "Unknown fixture")

    @app.get("/v1/history")
    def history():
        return {"selected": archive().selected, "matches": archive().index}

    @app.get(
        "/v1/matches/{key}", response_model=Analysis, response_model_exclude_none=True
    )
    def match(key: Key, model: Model = "Regression"):
        require(key)
        return archive().analyze(key, model)

    @app.post("/v1/batch")
    def batch(body: Batch):
        return [
            Analysis.model_validate(archive().analyze(k, body.model)).model_dump(
                mode="json", exclude_none=True
            )
            if k in archive().rows
            else {"id": k, "error": "Unknown fixture"}
            for k in body.ids
        ]

    @app.get("/v1/performance")
    def performance(group: str = "overall"):
        report = archive().report
        if group not in report["cohorts"]:
            raise HTTPException(404, "Unknown test group")
        return {
            "group": group,
            "available": list(report["cohorts"]),
            "selected": report["selected"],
            **report["cohorts"][group],
        }

    @app.get("/v1/research")
    def research(mode: Literal["Aman", "Seimbang", "Berani"] = "Seimbang"):
        return {
            "observed": sample(),
            "reconstruction": experiment(),
            "guest": guest(mode),
            "fixtures": list(fixtures()),
            "live_pairs": 0,
        }

    @app.post("/v1/conditional")
    def scenario(body: Example):
        return {
            "kind": "independent_conditional_scenario",
            "probabilities": conditional(
                body.home, body.away, CANDIDATES["Independent"]
            )["probabilities"],
        }

    @app.get("/v1/shortlist")
    def shortlist():
        return saved.list()

    @app.put("/v1/shortlist/{key}")
    def save(key: Key, body: Note):
        require(key)
        saved.put(key, body.note)
        return saved.list()

    @app.delete("/v1/shortlist/{key}")
    def remove(key: Key):
        require(key)
        saved.remove(key)
        return saved.list()

    @app.get("/v1/project", include_in_schema=False)
    def download():
        path = ROOT / ".local/touchline.zip"
        if not path.is_file():
            raise HTTPException(404, "Project archive has not been built")
        return FileResponse(path, filename="touchline-research.zip")

    return app


app = create_app()
