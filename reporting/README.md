# Reporting

Use this folder for reusable report formats and anonymized examples from customer debugging. A report should let a reader see what customers experienced, how often it happened, and what evidence supports the explanation.

For a single incident, record the expected and observed customer outcome, where the request first diverged, and how the next check or fix will be verified. For a pattern across requests, also state the time window, affected cohort, and unit counted. One request can generate several call attempts, so give the numerator and denominator for each rate.

For example, if three attempts belong to one request, count one affected request when describing customer impact. Use the three attempts when describing retry behavior. Keep identifiable case details in the team's access-controlled reporting system.
