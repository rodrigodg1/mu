-- These reserved upstream logins have public passwords, including GM accounts.
-- Keep their data but disable their logins before publishing game ports.
\set ON_ERROR_STOP on
BEGIN;
UPDATE data."Account" SET "State"=4
WHERE "LoginName" IN (
 'test0','test1','test2','test3','test4','test5','test6','test7','test8','test9',
 'test300','test400','testgm','testgm2','testunlock',
 'quest1','quest2','quest3','ancient','socket'
);
CREATE SCHEMA IF NOT EXISTS mu_lan;
CREATE TABLE IF NOT EXISTS mu_lan.bootstrap (
  version integer PRIMARY KEY,
  applied_at timestamp with time zone NOT NULL DEFAULT now()
);
INSERT INTO mu_lan.bootstrap(version) VALUES(1) ON CONFLICT DO NOTHING;
COMMIT;
