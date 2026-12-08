--
-- Copyright (c) 2011-2026 Ricardo do Canto
--
-- This file is part of the EnduranceTrio project.
--
-- Licensed under the Functional Software License (FSL), Version 1.1, ALv2 Future License
-- (the "License");
--
-- You may not use this file except in compliance with the License. You may obtain a copy
-- of the License at https://fsl.software/
--
-- THE SOFTWARE IS PROVIDED "AS IS" AND WITHOUT WARRANTIES OF ANY KIND, EXPRESS OR
-- IMPLIED, INCLUDING WITHOUT LIMITATION WARRANTIES OF FITNESS FOR A PARTICULAR
-- PURPOSE, MERCHANTABILITY, TITLE OR NON-INFRINGEMENT.
--
-- IN NO EVENT WILL WE HAVE ANY LIABILITY TO YOU ARISING OUT OF OR RELATED TO THE
-- SOFTWARE, INCLUDING INDIRECT, SPECIAL, INCIDENTAL OR CONSEQUENTIAL DAMAGES,
-- EVEN IF WE HAVE BEEN INFORMED OF THEIR POSSIBILITY IN ADVANCE.
--

-- Description: Inserts the data of the 1986 triathlon related events in Portugal

-- endurancetrio_hub.event table
--
INSERT INTO
  endurancetrio_hub.event (id, event_reference, title, start_date, end_date, city, county, district)
VALUES
  (4, '19860531NAC001', 'Triatlo UNICEF Setúbal', '1986-05-31', '1986-05-31', 'Setúbal', 'Setúbal', 'Setúbal'),
  (5, '19860614NAC001', 'Triatlo de Cascais', '1986-06-14', '1986-06-14', 'Cascais', 'Cascais', 'Lisboa'),
  (6, '19860719NAC001', 'Triatlo de Espinho', '1986-07-19', '1986-07-19', 'Espinho', 'Espinho', 'Aveiro'),
  (7, '19860815NAC001', 'Triatlo de Peniche', '1986-08-15', '1986-08-15', 'Peniche', 'Peniche', 'Leiria'),
  (8, '19860913NAC001', 'Triatlo de Tancos', '1986-09-13', '1986-09-13', 'Santa Margarida', 'Vila Nova da Barquinha', 'Santarém');

ALTER SEQUENCE endurancetrio_hub.seq_event_id RESTART WITH 9;


-- endurancetrio_hub.organizer table
--
INSERT INTO
  endurancetrio_hub.organizer (id, name, city, county, district, organizer_type)
VALUES
  (5, 'Organizador #5', 'Espinho', 'Espinho', 'Aveiro', 'PRIVATE'),
  (6, 'Pára-Clube Nacional "Os Bóinas Verdes"', 'Tancos', 'Santarém', 'Santarém', 'CLUB');

ALTER SEQUENCE endurancetrio_hub.seq_organizer_id RESTART WITH 7;


-- endurancetrio_hub.event_organizer table
--
INSERT INTO
  endurancetrio_hub.event_organizer (event_id, organizer_id)
VALUES
  (4, 3),
  (5, 3),
  (5, 4),
  (6, 5),
  (7, 2),
  (8, 6);


-- endurancetrio_hub.event_file table
--
INSERT INTO
  endurancetrio_hub.event_file (id, event_id, title, revision, is_active, file_name, file_type)
VALUES
  (7, 4, 'Regulamento', 1, true, '19860531NAC001-REG001-01.pdf', 'RULES'),
  (8, 4, 'Percursos', 1, true, '19860531NAC001-MAP001-01.pdf', 'COURSE_MAPS'),
  (9, 5, 'Cartaz', 1, true, '19860614NAC001-IMG001-01.jpg', 'POSTER'),
  (10, 5, 'Regulamento', 1, true, '19860614NAC001-REG001-01.pdf', 'RULES'),
  (11, 5, 'Percursos', 1, true, '19860614NAC001-MAP001-01.pdf', 'COURSE_MAPS'),
  (12, 7, 'Cartaz', 1, true, '19860815NAC001-IMG001-01.pdf', 'POSTER'),
  (13, 7, 'Regulamento', 1, true, '19860815NAC001-REG001-01.pdf', 'RULES'),
  (14, 8, 'Regulamento', 1, true, '19860913NAC001-REG001-01.pdf', 'RULES'),
  (15, 8, 'Percursos', 1, true, '19860913NAC001-MAP001-01.pdf', 'COURSE_MAPS');

ALTER SEQUENCE endurancetrio_hub.seq_event_file_id RESTART WITH 16;


-- endurancetrio_hub.distance table
--
INSERT INTO
  endurancetrio_hub.distance (id, distance_type)
VALUES
  (4, 'STANDARD'),
  (5, 'STANDARD'),
  (7, 'STANDARD'),
  (8, 'STANDARD');

ALTER SEQUENCE endurancetrio_hub.seq_distance_id RESTART WITH 9;


-- endurancetrio_hub.triathlon_distance table
--
INSERT INTO
  endurancetrio_hub.triathlon_distance (id, swim_distance, swim_laps, bike_distance, bike_laps, run_distance, run_laps)
VALUES
  (4, 1000, 1, 40000, 1, 10000, 1),
  (5, 1000, 1, 45000, 1, 10000, 1),
  (7, 900, 1, 35000, 1, 8000, 1),
  (8, 1000, 1, 45000, 1, 10000, 1);


-- endurancetrio_hub.course table
--
INSERT INTO
  endurancetrio_hub.course (id, event_id, title, sport, distance_id)
VALUES
  (4, 4, 'Triatlo Standard', 'TRIATHLON', 4),
  (5, 5, 'Triatlo Standard', 'TRIATHLON', 5),
  (6, 6, 'Triatlo', 'TRIATHLON', null),
  (7, 7, 'Triatlo Standard', 'TRIATHLON', 7),
  (8, 8, 'Triatlo Standard', 'TRIATHLON', 8);

ALTER SEQUENCE endurancetrio_hub.seq_course_id RESTART WITH 9;


-- endurancetrio_hub.race table
--
INSERT INTO
  endurancetrio_hub.race (id, race_reference, title, subtitle, gender_category, age_group_id, race_type, race_date, race_time, gun_time, air_temperature, race_status)
VALUES
  (10, '19860531NAC001-001', 'Triatlo UNICEF Setúbal', 'Geral', 'OPEN', 1, 'INDIVIDUAL_PARENT', '1986-05-31', '13:00:00', null, null, 'COMPLETED'),
  (11, '19860531NAC001-002', 'Triatlo UNICEF Setúbal', 'Femininos', 'FEMALE', 1, 'INDIVIDUAL_DERIVED', '1986-05-31', '13:00:00', null, null, 'COMPLETED'),
  (12, '19860531NAC001-003', 'Triatlo UNICEF Setúbal', 'Masculinos', 'MALE', 1, 'INDIVIDUAL_DERIVED', '1986-05-31', '13:00:00', null, null, 'COMPLETED'),
  (13, '19860614NAC001-001', 'Triatlo de Cascais', 'Geral', 'OPEN', 1, 'INDIVIDUAL_PARENT', '1986-06-14', '13:00:00', null, null, 'COMPLETED'),
  (14, '19860614NAC001-002', 'Triatlo de Cascais', 'Femininos', 'FEMALE', 1, 'INDIVIDUAL_DERIVED', '1986-06-14', '13:00:00', null, null, 'COMPLETED'),
  (15, '19860614NAC001-003', 'Triatlo de Cascais', 'Masculinos', 'MALE', 1, 'INDIVIDUAL_DERIVED', '1986-06-14', '13:00:00', null, null, 'COMPLETED'),
  (16, '19860815NAC001-001', 'Triatlo de Peniche', 'Geral', 'OPEN', 1, 'INDIVIDUAL_PARENT', '1986-08-15', '15:00:00', null, null, 'COMPLETED'),
  (17, '19860815NAC001-002', 'Triatlo de Peniche', 'Femininos', 'FEMALE', 1, 'INDIVIDUAL_DERIVED', '1986-08-15', '15:00:00', null, null, 'COMPLETED'),
  (18, '19860815NAC001-003', 'Triatlo de Peniche', 'Masculinos', 'MALE', 1, 'INDIVIDUAL_DERIVED', '1986-08-15', '15:00:00', null, null, 'COMPLETED'),
  (19, '19860913NAC001-001', 'Triatlo de Tancos', 'Geral', 'OPEN', 1, 'INDIVIDUAL_PARENT', '1986-09-13', '13:00:00', null, null, 'COMPLETED'),
  (20, '19860913NAC001-002', 'Triatlo de Tancos', 'Femininos', 'FEMALE', 1, 'INDIVIDUAL_DERIVED', '1986-09-13', '13:00:00', null, null, 'COMPLETED'),
  (21, '19860913NAC001-003', 'Triatlo de Tancos', 'Masculinos', 'MALE', 1, 'INDIVIDUAL_DERIVED', '1986-09-13', '13:00:00', null, null, 'COMPLETED');

ALTER SEQUENCE endurancetrio_hub.seq_race_id RESTART WITH 22;


-- endurancetrio_hub.triathlon_based_race table
--
INSERT INTO
  endurancetrio_hub.triathlon_based_race (id, water_temperature, wetsuit_rule)
VALUES
  (10, null, 'UNKNOWN'),
  (11, null, 'UNKNOWN'),
  (12, null, 'UNKNOWN'),
  (13, null, 'UNKNOWN'),
  (14, null, 'UNKNOWN'),
  (15, null, 'UNKNOWN'),
  (16, null, 'UNKNOWN'),
  (17, null, 'UNKNOWN'),
  (18, null, 'UNKNOWN'),
  (19, null, 'UNKNOWN'),
  (20, null, 'UNKNOWN'),
  (21, null, 'UNKNOWN');


-- Each race is linked to the course of the event that raced it: races 16-18 are the Peniche races
-- (course 7) and races 19-21 are the Tancos races (course 8). Course 6 belongs to the Espinho
-- event, for which there are no race records.

-- endurancetrio_hub.course_race table
--
INSERT INTO
  endurancetrio_hub.course_race (course_id, race_id)
VALUES
  (4, 10),
  (4, 11),
  (4, 12),
  (5, 13),
  (5, 14),
  (5, 15),
  (7, 16),
  (7, 17),
  (7, 18),
  (8, 19),
  (8, 20),
  (8, 21);


-- endurancetrio_hub.race_hierarchy table
--
INSERT INTO
  endurancetrio_hub.race_hierarchy (race_id, parent_race_id)
VALUES
  (10, 10),
  (11, 10),
  (13, 13),
  (14, 13),
  (16, 16),
  (17, 16),
  (19, 19),
  (20, 19);


-- endurancetrio_hub.results_file table
--
INSERT INTO
  endurancetrio_hub.results_file (id, race_id, title, subtitle, revision, is_active, file_name)
VALUES
  (9, 10, 'Triatlo UNICEF Setúbal', 'Geral', 1, true, '19860531NAC001-001A-01.pdf'),
  (10, 13, 'Triatlo de Cascais', 'Geral', 1, true, '19860614NAC001-001A-01.pdf'),
  (11, 16, 'Triatlo de Peniche', 'Geral', 1, true, '19860815NAC001-001A-01.pdf'),
  (12, 19, 'Triatlo de Tancos', 'Geral', 1, true, '19860913NAC001-001A-01.pdf');

ALTER SEQUENCE endurancetrio_hub.seq_results_file_id RESTART WITH 13;
