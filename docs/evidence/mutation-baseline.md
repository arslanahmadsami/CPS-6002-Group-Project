# Mutation testing results

**Mutation score: 83.3%** (194 killed of 233 mutants)

| Total | Killed | Survived | Timeout | No tests | Suspicious | Skipped |
|---|---|---|---|---|---|---|
| 233 | 194 | 39 | 0 | 0 | 0 | 0 |

## Per function

| Function | Mutants | Killed | Not killed |
|---|---|---|---|
| app/auth.py: is_locked | 3 | 2 | 1 |
| app/auth.py: is_safe_redirect | 17 | 5 | 12 |
| app/auth.py: register_failed_login | 17 | 15 | 2 |
| app/booking.py: booking_errors | 44 | 41 | 3 |
| app/booking.py: find_clash | 17 | 15 | 2 |
| app/booking.py: overlaps | 3 | 3 | 0 |
| app/booking.py: parse_date_time | 7 | 7 | 0 |
| app/permissions.py: can | 18 | 15 | 3 |
| app/status.py: change_status | 11 | 11 | 0 |
| app/status.py: is_allowed_transition | 5 | 3 | 2 |
| app/status.py: next_statuses | 4 | 2 | 2 |
| app/users.py: validate_new_user | 87 | 75 | 12 |

## Mutants not killed (39)

### app.permissions.x_can__mutmut_6 (survived)

```diff
-    if user is None or not getattr(user, "is_authenticated", False):
+    if user is None or not getattr(user, "is_authenticated", None):
```

### app.permissions.x_can__mutmut_9 (survived)

```diff
-    if user is None or not getattr(user, "is_authenticated", False):
+    if user is None or not getattr(user, "is_authenticated", ):
```

### app.permissions.x_can__mutmut_12 (survived)

```diff
-    if user is None or not getattr(user, "is_authenticated", False):
+    if user is None or not getattr(user, "is_authenticated", True):
```

### app.status.x_is_allowed_transition__mutmut_3 (survived)

```diff
-    return new in ALLOWED_TRANSITIONS.get(current, set())
+    return new in ALLOWED_TRANSITIONS.get(current, None)
```

### app.status.x_is_allowed_transition__mutmut_5 (survived)

```diff
-    return new in ALLOWED_TRANSITIONS.get(current, set())
+    return new in ALLOWED_TRANSITIONS.get(current, )
```

### app.status.x_next_statuses__mutmut_1 (survived)

```diff
-    return [s for s in EQUIPMENT_STATUSES if is_allowed_transition(current, s)]
+    return [s for s in EQUIPMENT_STATUSES if is_allowed_transition(None, s)]
```

### app.status.x_next_statuses__mutmut_2 (survived)

```diff
-    return [s for s in EQUIPMENT_STATUSES if is_allowed_transition(current, s)]
+    return [s for s in EQUIPMENT_STATUSES if is_allowed_transition(current, None)]
```

### app.auth.x_is_locked__mutmut_3 (survived)

```diff
-    return user.locked_until is not None and user.locked_until > now
+    return user.locked_until is not None and user.locked_until >= now
```

### app.auth.x_register_failed_login__mutmut_6 (survived)

```diff
-        user.failed_logins = 0
+        user.failed_logins = 1
```

### app.auth.x_register_failed_login__mutmut_15 (survived)

```diff
-            level=logging.WARNING,
-        )
+            )
```

### app.auth.x_is_safe_redirect__mutmut_1 (survived)

```diff
-    if not target or not target.startswith("/") or target.startswith("//"):
+    if not target or not target.startswith("/") and target.startswith("//"):
```

### app.auth.x_is_safe_redirect__mutmut_4 (survived)

```diff
-    if not target or not target.startswith("/") or target.startswith("//"):
+    if not target or target.startswith("/") or target.startswith("//"):
```

### app.auth.x_is_safe_redirect__mutmut_6 (survived)

```diff
-    if not target or not target.startswith("/") or target.startswith("//"):
+    if not target or not target.startswith("XX/XX") or target.startswith("//"):
```

### app.auth.x_is_safe_redirect__mutmut_8 (survived)

```diff
-    if not target or not target.startswith("/") or target.startswith("//"):
+    if not target or not target.startswith("/") or target.startswith("XX//XX"):
```

### app.auth.x_is_safe_redirect__mutmut_10 (survived)

```diff
-    if "\\" in target:
+    if "XX\\XX" in target:
```

### app.auth.x_is_safe_redirect__mutmut_11 (survived)

```diff
-    if "\\" in target:
+    if "\\" not in target:
```

### app.auth.x_is_safe_redirect__mutmut_12 (survived)

```diff
-        return False
+        return True
```

### app.auth.x_is_safe_redirect__mutmut_13 (survived)

```diff
-    parts = urlsplit(target)
+    parts = None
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

### app.auth.x_is_safe_redirect__mutmut_16 (survived)

```diff
-    return not parts.scheme and not parts.netloc
+    return parts.scheme and not parts.netloc
```

### app.auth.x_is_safe_redirect__mutmut_17 (survived)

```diff
-    return not parts.scheme and not parts.netloc
+    return not parts.scheme and parts.netloc
```

### app.users.x_validate_new_user__mutmut_5 (survived)

```diff
-        "name": data.get("name", "").strip(),
+        "name": data.get("name", None).strip(),
```

### app.users.x_validate_new_user__mutmut_7 (survived)

```diff
-        "name": data.get("name", "").strip(),
+        "name": data.get("name", ).strip(),
```

### app.users.x_validate_new_user__mutmut_10 (survived)

```diff
-        "name": data.get("name", "").strip(),
+        "name": data.get("name", "XXXX").strip(),
```

### app.users.x_validate_new_user__mutmut_15 (survived)

```diff
-        "email": data.get("email", "").strip().lower(),
+        "email": data.get("email", None).strip().lower(),
```

### app.users.x_validate_new_user__mutmut_17 (survived)

```diff
-        "email": data.get("email", "").strip().lower(),
+        "email": data.get("email", ).strip().lower(),
```

### app.users.x_validate_new_user__mutmut_20 (survived)

```diff
-        "email": data.get("email", "").strip().lower(),
+        "email": data.get("email", "XXXX").strip().lower(),
```

### app.users.x_validate_new_user__mutmut_24 (survived)

```diff
-        "role": data.get("role", ""),
+        "role": data.get("role", None),
```

### app.users.x_validate_new_user__mutmut_26 (survived)

```diff
-        "role": data.get("role", ""),
+        "role": data.get("role", ),
```

### app.users.x_validate_new_user__mutmut_29 (survived)

```diff
-        "role": data.get("role", ""),
+        "role": data.get("role", "XXXX"),
```

### app.users.x_validate_new_user__mutmut_33 (survived)

```diff
-        "password": data.get("password", ""),
+        "password": data.get("password", None),
```

### app.users.x_validate_new_user__mutmut_35 (survived)

```diff
-        "password": data.get("password", ""),
+        "password": data.get("password", ),
```

### app.users.x_validate_new_user__mutmut_38 (survived)

```diff
-        "password": data.get("password", ""),
+        "password": data.get("password", "XXXX"),
```

### app.booking.x_find_clash__mutmut_4 (survived)

```diff
-    bookings = Booking.query.filter_by(equipment_id=equipment.id, status="active")
+    bookings = Booking.query.filter_by(status="active")
```

### app.booking.x_find_clash__mutmut_9 (survived)

```diff
-            continue
+            break
```

### app.booking.x_booking_errors__mutmut_2 (survived)

```diff
-        return ["Choose a piece of equipment."]
+        return ["XXChoose a piece of equipment.XX"]
```

### app.booking.x_booking_errors__mutmut_5 (survived)

```diff
-    if start is None or end is None:
+    if start is None and end is None:
```

### app.booking.x_booking_errors__mutmut_8 (survived)

```diff
-        return ["Enter a valid date, start time and end time."]
+        return ["XXEnter a valid date, start time and end time.XX"]
```

Quality gate (at least 90%): **FAILED**
