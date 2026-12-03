# Test Suite

Unit and integration tests for Stridify.

## Running Tests

Run all tests:
```bash
python manage.py test tests
```

Run specific test module:
```bash
python manage.py test tests.test_cadence_fix
```

Run with verbose output:
```bash
python manage.py test tests -v 2
```

## Test Files

### Runners Tests (`tests/runners/`)
- `test_cadence_fix.py` - Cadence calculation with pace-dependent strides

### Music Tests (`tests/music/`)
- (Add music-related tests here)

### Playlists Tests (`tests/playlists/`)
- (Add playlist tests here)

## Test File Naming

- Use `test_*.py` prefix for pytest/Django discovery
- Describe what's being tested: `test_cadence_calculation.py`, `test_oauth_flow.py`
- Keep tests focused on a single feature

## Writing New Tests

Convert debug scripts to proper tests by:
1. Moving to `tests/` with `test_` prefix
2. Using Django's TestCase or unittest.TestCase
3. Adding assertions instead of print statements
4. Creating setUp/tearDown methods for fixtures
