# Discrepancy report on Phase 1 (`87bf602`)

**Numerical errors found: none.** 12 of 12 corridor cases and T5 reproduce. Nothing on the Phase 1 branch was changed.

| # | Type | Phase 1 statement | Finding | Suggested change |
|---|---|---|---|---|
| D1 | Scope | The instance shows "how the original second-order price detects" the gap | True, but two linear clique cuts also close it, and so does path deletion at T = 60. meet10 gives no evidence that SOP adds anything to a strengthened LP. | State this beside the main result. |
| D2 | Open question, now settled | A clique cut "could remove this witness. Its effect on other optima has not been tested" | The four-column cut leaves the LP at 20. Lifted general cliques give 30. | Add the result. |
| D3 | Overgeneral | "A second waiting place at Y removes the gap" | Only without an arrival headway. With g = 10 and no track limit the gap is again 10. | Add "when no arrival headway is imposed". |
| D4 | Overgeneral | Unrestricted E1 buffers remove this gap | Same qualification as D3. | Same. |
| D5 | Dependence | Threshold ρ = 1 | Phase 1 says it may not hold for other duals or time steps. Now quantified: 1 to 10 over LP-optimal prices, 0.5 with the best prices, and proportional to the time step. | Report the range. |
| D6 | Incomplete | "At ρ = 1 a legal and an illegal minimizer tie" | 23 legal and 672 illegal minimisers tie. | Give the counts; use ρ > 1 when a timetable is wanted. |
| D7 | Horizon effect | Release comparisons stop at T = 60 | For releases 11 to 19 the LP jumps and the gap vanishes only because T = 60 binds. At T = 90 the gap is 20 − d. Phase 1 did not report these releases, so nothing it states is wrong. | Use T ≥ 90 for any release sweep. |
| D8 | Proof wording | "W cannot start YB after E clears it" | Uses T = 60. The optimum remains 30 for longer horizons, by a one-line extra case. | Add the case. |
| D9 | Verification gap | `check.py` asserts IP = 20 + d from the README proof | It does not compute an integer lower bound. Now covered by enumeration, DP and two MILP solvers. | Cite Phase 2. |
| D10 | Model realism | "One waiting place" | It means two tracks, one of which may never hold a standing train. The usual passing loop, where either track may hold a train, has gap 0 at g = 0 and 10 at g = 10. | Prefer the 2007 arrival headway as the source of the gap. |

## What this means for the next phase

* **Use the 2007 model with g ≥ h as the base case.** It gives the same gap of 10 from published constraints, without the special waiting rule.
* **Compare SOP with a clique-strengthened LP, not only with the plain path LP.** Two-train instances cannot separate them, because cliques always close the gap. At least three trains and a horizon that does not bind are needed.
* **Do not fix μ at the LP dual** when measuring SOP. It is not the best choice even here.
