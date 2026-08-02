# Network Segmentation Policy

Nexora Technologies enforces network segmentation between production, staging, corporate, and guest environments. Systems handling customer data reside in dedicated segments with explicit, default-deny firewall rules between zones.

Traffic crossing a segment boundary is permitted only where a documented business need exists, and every allow rule names an owner and a review date. Firewall rule sets are reviewed quarterly and unused rules are removed.

Management interfaces are never exposed directly to the internet and are reachable only from an administrative segment.
