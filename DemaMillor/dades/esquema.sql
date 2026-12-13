-- Base local de la aplicación. Las cuentas se crean en la primera alta.
-- Las muestras del entrenamiento sintético se mantienen aparte en el CSV.
CREATE TABLE IF NOT EXISTS accounts(
 email TEXT PRIMARY KEY, salt TEXT NOT NULL, digest TEXT NOT NULL, lang TEXT NOT NULL,
 ms_type TEXT NOT NULL CHECK(ms_type IN ('rrms','spms','ppms','unknown','no_answer')),
 impact TEXT NOT NULL, active TEXT NOT NULL, edss_value REAL, place TEXT NOT NULL, expenses TEXT
);
CREATE TABLE IF NOT EXISTS entries(
 email TEXT NOT NULL REFERENCES accounts ON DELETE CASCADE,
 day TEXT NOT NULL, sleep TEXT NOT NULL, quality INTEGER NOT NULL CHECK(quality BETWEEN 0 AND 10),
 fatigue INTEGER NOT NULL CHECK(fatigue BETWEEN 0 AND 10), stress INTEGER NOT NULL CHECK(stress BETWEEN 0 AND 10),
 activity INTEGER NOT NULL CHECK(activity BETWEEN 0 AND 10), symptoms TEXT NOT NULL, severity TEXT NOT NULL,
 peak INTEGER CHECK(peak BETWEEN 0 AND 10), notes TEXT NOT NULL, saved_at TEXT NOT NULL,
 source_max INTEGER NOT NULL DEFAULT 10 CHECK(source_max IN (4,10)),
 CHECK(source_max=4 OR (typeof(quality)='integer' AND typeof(fatigue)='integer'
    AND typeof(stress)='integer' AND typeof(activity)='integer'
    AND (peak IS NULL OR typeof(peak)='integer'))),
 PRIMARY KEY(email,day)
);
CREATE TABLE IF NOT EXISTS forecasts(
 email TEXT NOT NULL, issued TEXT NOT NULL, target TEXT NOT NULL, created_at TEXT NOT NULL,
 fatigue REAL NOT NULL, peak REAL NOT NULL, weather TEXT NOT NULL, inputs TEXT NOT NULL,
 result TEXT NOT NULL, personal TEXT NOT NULL,
 PRIMARY KEY(email,target), UNIQUE(email,issued),
 FOREIGN KEY(email,issued) REFERENCES entries(email,day) ON DELETE CASCADE,
 CHECK(target=date(issued,'+1 day')), CHECK(fatigue BETWEEN 0 AND 10), CHECK(peak BETWEEN 0 AND 10)
);
