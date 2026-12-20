# Integration Blockers

| Blocker | Impact | Current Mitigation | Resolution Path |
|---|---|---|---|
| No Telecom Operator Access | Cannot query live 3GPP LMF/LCS/LPP endpoints | Implement Adapter A contract + mock/replay harness (`BLOCKED_BY_EXTERNAL_DEPENDENCY`) | Obtain formal operator sandbox/credentials |
| Docker Desktop Daemon Stopped | Cannot start PostgreSQL+PostGIS container right now | Use SQLite/in-memory or local SQLAlchemy tests while keeping PostGIS migrations & `docker-compose.yml` ready | Start Docker Desktop |
| JDK Not on PATH | Cannot compile Android Kotlin APK locally via CLI | Scaffold complete Kotlin project & verify syntax; test via Android Studio or install JDK 17 | Install JDK 17 / Android Studio |
