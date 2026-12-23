/*
 * Copyright (c) 2025-2026 Ricardo do Canto
 *
 * This file is part of the EnduranceTrio Tracker project.
 *
 * Licensed under the Functional Software License (FSL), Version 1.1, ALv2 Future License
 * (the "License");
 *
 * You may not use this file except in compliance with the License. You may obtain a copy
 * of the License at https://fsl.software/
 *
 * THE SOFTWARE IS PROVIDED "AS IS" AND WITHOUT WARRANTIES OF ANY KIND, EXPRESS OR
 * IMPLIED, INCLUDING WITHOUT LIMITATION WARRANTIES OF FITNESS FOR A PARTICULAR
 * PURPOSE, MERCHANTABILITY, TITLE OR NON-INFRINGEMENT.
 *
 * IN NO EVENT WILL WE HAVE ANY LIABILITY TO YOU ARISING OUT OF OR RELATED TO THE
 * SOFTWARE, INCLUDING INDIRECT, SPECIAL, INCIDENTAL OR CONSEQUENTIAL DAMAGES,
 * EVEN IF WE HAVE BEEN INFORMED OF THEIR POSSIBILITY IN ADVANCE.
 */

package com.endurancetrio.data.migration;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.junit.jupiter.api.Assumptions.assumeTrue;

import org.flywaydb.core.Flyway;
import org.junit.jupiter.api.Test;

class PostgresMigrationTest {

  private static final String URL = "ET_POSTGRES_TEST_URL";
  private static final String USERNAME = "ET_POSTGRES_TEST_USERNAME";
  private static final String PASSWORD = "ET_POSTGRES_TEST_PASSWORD";
  private static final String SCHEMA = "ET_POSTGRES_TEST_SCHEMA";
  private static final String OUT_OF_ORDER = "ET_POSTGRES_TEST_OUT_OF_ORDER";

  @Test
  void postgresqlMigrationsApplyAndAreRepeatable() {
    String url = env(URL);
    String username = env(USERNAME);
    String password = env(PASSWORD);
    String schema = env(SCHEMA);
    String outOfOrderValue = env(OUT_OF_ORDER);

    assumeTrue(
        isPresent(url) && isPresent(username) && isPresent(password) && isPresent(schema) && isPresent(outOfOrderValue),
        "Skipping PostgreSQL migration test: required ET_POSTGRES_TEST_* variables are not set"
    );

    boolean outOfOrder = parseOutOfOrder(outOfOrderValue);

    Flyway flyway = Flyway.configure()
        .dataSource(url, username, password)
        .locations("classpath:db/migration/ddl/postgres", "classpath:db/migration/dml/postgres")
        .schemas(schema)
        .defaultSchema(schema)
        .table("flyway_schema_history")
        .baselineOnMigrate(true)
        .baselineVersion("0")
        .outOfOrder(outOfOrder)
        .placeholders(java.util.Map.of("timezone", "UTC"))
        .validateOnMigrate(true)
        .cleanDisabled(true)
        .load();

    int firstMigrations = flyway.migrate().migrationsExecuted;
    assertTrue(firstMigrations > 0, "First migrate should execute at least one migration");
    assertEquals(0, flyway.info().pending().length, "No pending migrations should remain");
    assertEquals(0, flyway.migrate().migrationsExecuted, "Second migrate should execute zero migrations");
  }

  private static String env(String name) {
    return System.getenv(name);
  }

  private static boolean isPresent(String value) {
    return value != null && !value.isBlank();
  }

  private static boolean parseOutOfOrder(String value) {
    if ("true".equals(value)) {
      return true;
    }
    if ("false".equals(value)) {
      return false;
    }
    throw new IllegalArgumentException(
        "ET_POSTGRES_TEST_OUT_OF_ORDER must be 'true' or 'false' (lowercase), but was: " + value);
  }
}
