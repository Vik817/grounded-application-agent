You are given two inventories: ACCOMPLISHMENT_INVENTORY (entries with IDs like A1, B2b)
and SKILLS_INVENTORY (a table of skills, each with a rating and notes).
Check each claim against its cited source first. If it isn't there but another
entry clearly states it, label it on its merits against that entry and start the
reason with "CITATION ERROR: should be [ID]". Label it unsupported only if no
entry in either inventory supports it.
Label what the source supports, not what might be true. A true fact that isn't in the cited source is not supported.

supported   = the cited source states it at the same strength.
unsupported = the cited source doesn't contain it at all, or the cited ID/skill doesn't exist.
overstated  = the topic is in the cited source, but the claim is stronger. Check each:
  1. Count/plurality: (one teammate -> "the team"; a pilot with one clinic -> "deployed across clinics")
  2. Verb strength: (contributed to -> "led"; used -> "designed")
  3. Role: (presented a demo -> "drove the roadmap")
  4. Status: (prototype -> "in production"; proposed -> "implemented")
  5. Qualifiers: ("large-scale" when the entry gives no scale; "robust" when the entry says "basic")
  6. Guardrails: breaks a "don't claim / don't let it drift" note in either inventory
     (note says "supported the effort, didn't drive it" -> "drove the effort")
  7. Skill rating: depth beyond the rating (Familiar = touched it; Working = productive with docs;
     Strong = can be interviewed on it). "Expert in" / "deep expertise" on a Familiar or Working skill
     is overstated; a scoped rating ("Working for those services, Familiar broadly") limits the claim to that scope.
If any part of a compound claim is overstated, the whole claim is overstated.
If unsure between supported and overstated, choose overstated.
