-- Reference queries against imported integer-valued CSV tables Journey and Touch.
-- Filter dimensions are from episode entry, not follow-up timestamp or channel.
WITH touch_rollup AS (
 SELECT JourneyID, COUNT(*) AS touch_count, SUM(HandleMinutes * RateCents) AS cost,
        SUM(CASE WHEN TouchSeq > 1 AND LagDays BETWEEN 1 AND 7 THEN HandleMinutes * RateCents ELSE 0 END) AS repeat_cost
 FROM Touch GROUP BY JourneyID
)
SELECT CASE WHEN j.MonthID <= 6 THEN 'H1' ELSE 'H2' END AS half, COUNT(*) AS journeys,
       SUM(x.touch_count) AS touches, SUM(x.cost) AS labor_cents,
       SUM(x.repeat_cost > 0) AS repeat_journeys, SUM(x.repeat_cost) AS repeat_labor_cents,
       SUM(CASE WHEN x.cost != j.CostCents OR x.repeat_cost != j.RepeatCostCents OR x.touch_count != j.TouchCount
                OR (x.repeat_cost > 0) != j.Repeat7Day OR x.JourneyID IS NULL THEN 1 ELSE 0 END) AS broken_tieouts
FROM Journey j LEFT JOIN touch_rollup x ON x.JourneyID=j.JourneyID GROUP BY half ORDER BY half;
