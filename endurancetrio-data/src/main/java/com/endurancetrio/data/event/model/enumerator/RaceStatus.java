/*
 * Copyright (c) 2011-2026 Ricardo do Canto
 *
 * This file is part of the EnduranceTrio project.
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

package com.endurancetrio.data.event.model.enumerator;

import com.endurancetrio.data.event.model.entity.Race;

/**
 * The {@link RaceStatus} enum represents the lifecycle status of a {@link Race}, i.e. whether the
 * race itself was completed. It is independent of the availability of its result data, which is
 * tracked separately by {@link ResultStatus}.
 * <p>
 * It includes the following constants:
 * <ul>
 *   <li>
 *     {@link #PLANNED} : used for the {@link Race races} that were planned but never completed
 *     — i.e. the race did not take place or did not produce a result set. A race may be planned
 *     and never completed even when the surrounding event did take place (for example, a derived
 *     women's classification for which not enough women competed).
 *   </li>
 *   <li>
 *     {@link #COMPLETED} : used for the {@link Race races} that took place and were completed.
 *     A completed race may have a full, partial or empty result set, as described by its
 *     {@link ResultStatus}; a race with starters but no finishers is still completed (its result
 *     set carries the DNF rows).
 *   </li>
 * </ul>
 */
public enum RaceStatus {
  PLANNED("PLANNED"),
  COMPLETED("COMPLETED");

  private final String code;

  RaceStatus(String code) {
    this.code = code;
  }

  public String getCode() {
    return code;
  }

  @Override
  public String toString() {
    return code;
  }
}
