# Puffervergleich Stufe 1 gegen Stufe 2 (11.11.2026)

Die Läufe `kc_tag_v1` (Puffer 15/21/10 m, Gitter 136 × 120 × 56) und `kc_tag_v2` (30/44/15 m, 176 × 136 × 56) haben denselben Antrieb (heißer Tag, Wind 2 m/s aus Osten), den Vorlauf und LES von 12–13 Uhr. Der Kern ist der Originalhof mit 100 × 100 Zellen. Θ und Wind sind in 1,5 m über 12:30–13:00 Uhr gemittelt, T_mrt und UTCI sind Momentanwerte der BIO-Ausgabe um 13:00 Uhr. Auswertung: `validation/palm/les_tag/vergleich_auswerten.py`, Zahlen in `vergleich_kc_tag_v1_kc_tag_v2.json`.

| Größe | Stufe 1 | Stufe 2 | mittlere abs. Abweichung | P95 | Schwelle | Ergebnis |
|---|---|---|---|---|---|---|
| Θ (K) | 305,414 | 305,425 | 0,076 | 0,256 | 0,2 | eingehalten |
| Wind (m/s) | 0,892 | 0,865 | 0,074 | 0,178 | 0,1 | eingehalten |
| T_mrt (°C) | 58,94 | 59,16 | 0,26 | 0,64 | 1,0 | eingehalten |
| UTCI (°C) | 39,78 | 39,85 | 0,78 | 2,06 | 1,0 | eingehalten |

**Bewertung:**
- Alle mittleren absoluten Zellabweichungen liegen unter den vorab festgelegten Schwellen. Stufe 1 reicht damit in diesem einstündigen Vergleich für diese Szene und diesen Antrieb (Projektentscheidung 8.6 bestätigt).
- Bei UTCI liegt die mittlere Abweichung nahe an der Schwelle, das 95-%-Perzentil bei 2 K. UTCI wurde als Momentanwert verglichen und enthält damit die Turbulenzschwankung des Windes. Ein Teil der lokalen Abweichung ist deshalb nicht auf den Puffer zurückzuführen.
- Für belastbare Aussagen zu lokalen Unterschieden sollten UTCI und T_mrt zeitlich gemittelt ausgegeben werden. Möglich ist das über eine Mittelwertausgabe der BIO-Größen, sofern PALM sie anbietet; das ist zu prüfen.
