# Mutation testing results

**Mutation score: 98.3%** (229 killed of 233 mutants)

| Total | Killed | Survived | Timeout | No tests | Suspicious | Skipped |
|---|---|---|---|---|---|---|
| 233 | 229 | 4 | 0 | 0 | 0 | 0 |

## Per function

| Function | Mutants | Killed | Not killed |
|---|---|---|---|
| app/auth.py: is_locked | 3 | 3 | 0 |
| app/auth.py: is_safe_redirect | 17 | 15 | 2 |
| app/auth.py: register_failed_login | 17 | 17 | 0 |
| app/booking.py: booking_errors | 44 | 44 | 0 |
| app/booking.py: find_clash | 17 | 16 | 1 |
| app/booking.py: overlaps | 3 | 3 | 0 |
| app/booking.py: parse_date_time | 7 | 7 | 0 |
| app/permissions.py: can | 18 | 17 | 1 |
| app/status.py: change_status | 11 | 11 | 0 |
| app/status.py: is_allowed_transition | 5 | 5 | 0 |
| app/status.py: next_statuses | 4 | 4 | 0 |
| app/users.py: validate_new_user | 87 | 87 | 0 |

## Mutants not killed (4)

### app.booking.x_find_clash__mutmut_9 (survived)

```diff
-            continue
+            break
```

### app.auth.x_is_safe_redirect__mutmut_14 (survived)

```diff
-    parts = urlsplit(target)
+    parts = urlsplit(None)
```

### app.auth.x_is_safe_redirect__mutmut_15 (survived)

```diff
-    return not parts.scheme and not parts.netloc
+    return not parts.scheme or not parts.netloc
```

### app.permissions.x_can__mutmut_6 (survived)

```diff
-    if user is None or not getattr(user, "is_authenticated", False):
+    if user is None or not getattr(user, "is_authenticated", None):
```

Quality gate (at least 90%): **passed**
