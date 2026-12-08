"""Descripciones de LinkedIn bajadas aparte y solo para ofertas nuevas.

JobSpy baja la página de cada oferta de cada búsqueda, también las que ya teníamos de
ejecuciones anteriores, y LinkedIn corta con 429 a las pocas decenas: muchas ofertas
nuevas se quedaban sin descripción (y el prefiltro las tiraba por no mencionar el remoto).
Aquí se piden solo las que faltan, con pausas, y se paran al primer bloqueo seguido.
"""

from __future__ import annotations

import logging
import random
import re
import time

log = logging.getLogger("chainsout.linkedin")

_ID = re.compile(r"/jobs/view/(?:[^/?]*-)?(\d+)")


def job_id(url: str) -> str | None:
    m = _ID.search(url or "")
    return m.group(1) if m else None


class _Capture(logging.Handler):
    def __init__(self):
        super().__init__(logging.WARNING)
        self.messages: list[str] = []

    def emit(self, record):
        self.messages.append(record.getMessage())


class Fetcher:
    """Baja descripción, jornada y salario de la página pública de una oferta."""

    def __init__(self, pause=(3.0, 7.0), max_blocks: int = 3):
        from jobspy.linkedin import LinkedIn
        from jobspy.linkedin.constant import headers
        from jobspy.model import ScraperInput
        from jobspy.util import RequestsRotating, create_session

        self.li = LinkedIn()
        self.li.scraper_input = ScraperInput(site_name=["linkedin"])
        self.li.session = create_session(RequestsRotating(None, clear_cookies=True),
                                         self.li.scraper_input, headers)
        self.cap = _Capture()
        self.li.log.addHandler(self.cap)
        self.pause, self.max_blocks = pause, max_blocks
        self.blocks = 0  # bloqueos seguidos
        self.calls = 0

    @property
    def blocked(self) -> bool:
        return self.blocks >= self.max_blocks

    def details(self, url: str) -> dict | None:
        """Campos de la oferta, o None si no se pudo (bloqueo, redirección...)."""
        jid = job_id(url)
        if not jid or self.blocked:
            return None
        if self.calls:
            time.sleep(random.uniform(*self.pause))
        self.calls += 1
        self.cap.messages.clear()
        d = self.li._fetch_details(jid)
        if any("429" in m or "403" in m for m in self.cap.messages):
            self.blocks += 1
            return None
        self.blocks = 0
        if not d.get("description"):
            return None
        jt = d.get("job_type") or []
        return {
            "description": d["description"],
            "job_type": ", ".join(getattr(t, "name", str(t)).lower() for t in jt),
            "salary_min": d.get("min_amount"), "salary_max": d.get("max_amount"),
            "currency": d.get("currency") or "",
            "salary_interval": getattr(d.get("interval"), "value", d.get("interval")) or "",
        }
