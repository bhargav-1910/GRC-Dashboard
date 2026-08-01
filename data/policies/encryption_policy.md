# Encryption Policy

Nexora Technologies protects sensitive data using strong encryption both when it is stored and when it moves across networks.

Encryption at rest is applied to all production databases and object storage using industry-standard algorithms, with keys managed through a dedicated key management service. No sensitive data may be stored unencrypted on disk.

Encryption in transit is enforced for all internal and external network traffic. TLS 1.2 or higher is required for every client and service connection, and plaintext protocols are disabled on all production endpoints.

Encryption keys are rotated on a scheduled basis and access to key material is restricted to authorized systems only.
