# Clock Synchronization Policy

Nexora Technologies synchronises the clocks of all production systems to a common, authoritative time source. Accurate clock synchronization is required so that log entries from different systems can be correlated reliably during an investigation.

All servers, network devices, and security appliances point at the approved internal time servers, which in turn synchronise with trusted external sources. Systems must record timestamps in UTC.

Time drift is monitored automatically, and any host drifting beyond an acceptable tolerance raises an alert for the Platform team to investigate.
