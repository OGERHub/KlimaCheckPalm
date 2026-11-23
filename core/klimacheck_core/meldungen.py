"""Fachmeldungen mit Sprachschlüssel und typisierten Parametern."""


class Meldung(ValueError):
    """Der bisherige deutsche Text bleibt für bestehende Aufrufer verfügbar."""

    def __init__(self, code: str, deutsch: str, **params):
        super().__init__(deutsch)
        self.code = code
        self.params = params
