import sys
from types import SimpleNamespace

import pytest

from pytest_deadfixtures.plugin import (
    DUPLICATE_FIXTURES_HEADLINE,
    EXIT_CODE_ERROR,
    EXIT_CODE_SUCCESS,
    IGNORED_FIXTURES_HEADLINE,
    UNUSED_FIXTURES_FOUND_HEADLINE,
    UNUSED_FIXTURES_NOT_FOUND_HEADLINE,
    get_used_fixturesdefs,
)


def test_error_exit_code_on_dead_fixtures_found(pytester):
    pytester.makepyfile(
        """
            import pytest


            @pytest.fixture()
            def some_fixture():
                return 1
        """
    )

    result = pytester.runpytest("--dead-fixtures")

    assert result.ret == EXIT_CODE_ERROR


def test_success_exit_code_on_dead_fixtures_found(pytester):
    pytester.makepyfile(
        """
        import pytest


        @pytest.fixture()
        def some_fixture():
            return 1


        def test_simple(some_fixture):
            assert 1 == some_fixture
    """
    )

    result = pytester.runpytest("--dead-fixtures")

    assert result.ret == EXIT_CODE_SUCCESS


def test_success_exit_code_on_parametrized_fixture_found(pytester):
    pytester.makepyfile(
        """
        import pytest

        not_a_fixture_one = 1

        not_a_fixture_two = 2

        @pytest.fixture()
        def some_fixture():
            return 1

        @pytest.fixture()
        def some_other_fixture():
            return 2

        @pytest.mark.parametrize('indirect_fixture,indirect_not_a_fixture',
            [('some_fixture', not_a_fixture_one), ('some_other_fixture', not_a_fixture_two)],
        )
        def test_simple(indirect_fixture, indirect_not_a_fixture):
            assert request.getfixturevalue(indirect_fixture) == indirect_not_a_fixture
    """
    )

    result = pytester.runpytest("--dead-fixtures")

    assert result.ret == EXIT_CODE_SUCCESS


def test_dont_list_autouse_fixture(pytester, message_template):
    pytester.makepyfile(
        """
        import pytest


        @pytest.fixture(autouse=True)
        def autouse_fixture():
            return 1


        def test_simple():
            assert 1 == 1
    """
    )

    result = pytester.runpytest("--dead-fixtures")
    message = message_template.format("autouse_fixture", "test_dont_list_autouse_fixture")

    assert message not in result.stdout.str()


def test_dont_list_same_file_fixture(pytester, message_template):
    pytester.makepyfile(
        """
        import pytest


        @pytest.fixture()
        def same_file_fixture():
            return 1


        def test_simple(same_file_fixture):
            assert 1 == same_file_fixture
    """
    )

    result = pytester.runpytest("--dead-fixtures")
    message = message_template.format(
        "same_file_fixture", "test_dont_list_same_file_fixture"
    )

    assert message not in result.stdout.str()


def test_list_same_file_unused_fixture(pytester, message_template):
    pytester.makepyfile(
        """
        import pytest


        @pytest.fixture()
        def same_file_fixture():
            return 1


        def test_simple():
            assert 1 == 1
    """
    )

    result = pytester.runpytest("--dead-fixtures")
    message = message_template.format(
        "same_file_fixture", "test_list_same_file_unused_fixture"
    )
    output = result.stdout.str()

    assert message in output
    assert UNUSED_FIXTURES_FOUND_HEADLINE.format(count=1) in output


def test_list_same_file_multiple_unused_fixture(pytester, message_template):
    pytester.makepyfile(
        """
        import pytest


        @pytest.fixture()
        def same_file_fixture():
            return 1

        @pytest.fixture()
        def plus_same_file_fixture():
            return 2


        def test_simple():
            assert 1 == 1
    """
    )

    result = pytester.runpytest("--dead-fixtures")
    first = message_template.format(
        "same_file_fixture", "test_list_same_file_multiple_unused_fixture"
    )
    second = message_template.format(
        "plus_same_file_fixture", "test_list_same_file_multiple_unused_fixture"
    )
    output = result.stdout.str()

    assert first in output
    assert second in output
    assert output.index(first) < output.index(second)
    assert UNUSED_FIXTURES_FOUND_HEADLINE.format(count=2) in output


def test_dont_list_conftest_fixture(pytester, message_template):
    pytester.makepyfile(
        conftest="""
        import pytest


        @pytest.fixture()
        def conftest_fixture():
            return 1
    """
    )

    pytester.makepyfile(
        """
        import pytest


        def test_conftest_fixture(conftest_fixture):
            assert 1 == conftest_fixture
    """
    )

    result = pytester.runpytest("--dead-fixtures")
    message = message_template.format("conftest_fixture", "conftest")

    assert message not in result.stdout.str()


def test_list_conftest_unused_fixture(pytester, message_template):
    pytester.makepyfile(
        conftest="""
        import pytest


        @pytest.fixture()
        def conftest_fixture():
            return 1
    """
    )

    pytester.makepyfile(
        """
        import pytest


        def test_conftest_fixture():
            assert 1 == 1
    """
    )

    result = pytester.runpytest("--dead-fixtures")
    message = message_template.format("conftest_fixture", "conftest")

    assert message in result.stdout.str()


def test_list_conftest_multiple_unused_fixture(pytester, message_template):
    pytester.makepyfile(
        conftest="""
        import pytest


        @pytest.fixture()
        def conftest_fixture():
            return 1

        @pytest.fixture()
        def plus_conftest_fixture():
            return 2
    """
    )

    pytester.makepyfile(
        """
        import pytest


        def test_conftest_fixture():
            assert 1 == 1
    """
    )

    result = pytester.runpytest("--dead-fixtures")

    first = message_template.format("conftest_fixture", "conftest")
    second = message_template.format("plus_conftest_fixture", "conftest")
    output = result.stdout.str()

    assert first in output
    assert second in output
    assert output.index(first) < output.index(second)


def test_dont_list_decorator_usefixtures(pytester, message_template):
    pytester.makepyfile(
        """
        import pytest


        @pytest.fixture()
        def decorator_usefixtures():
            return 1


        @pytest.mark.usefixtures('decorator_usefixtures')
        def test_decorator_usefixtures():
            assert 1 == decorator_usefixtures
    """
    )

    result = pytester.runpytest("--dead-fixtures")
    message = message_template.format(
        "decorator_usefixtures", "test_dont_list_decorator_usefixtures"
    )

    assert message not in result.stdout.str()


def test_write_docs_when_verbose(pytester):
    pytester.makepyfile(
        """
        import pytest


        @pytest.fixture()
        def some_fixture():
            '''Blabla fixture docs'''
            return 1


        def test_simple():
            assert 1 == 1
    """
    )

    result = pytester.runpytest("--dead-fixtures", "-v")

    assert "Blabla fixture docs" in result.stdout.str()


def test_repeated_fixtures_not_found(pytester):
    pytester.makepyfile(
        """
        import pytest


        @pytest.fixture()
        def some_fixture():
            return 1


        def test_simple(some_fixture):
            assert 1 == some_fixture
    """
    )

    result = pytester.runpytest("--dup-fixtures")

    assert DUPLICATE_FIXTURES_HEADLINE not in result.stdout.str()


def test_repeated_fixtures_found(pytester):
    pytester.makepyfile(
        """
        import pytest


        class SomeClass:
            a = 1

            def spam(self):
                return 'and eggs'


        @pytest.fixture()
        def someclass_fixture():
            return SomeClass()


        @pytest.fixture()
        def someclass_samefixture():
            return SomeClass()


        def test_simple(someclass_fixture):
            assert 1 == 1

        def test_simple_again(someclass_samefixture):
            assert 2 == 2
    """
    )

    result = pytester.runpytest("--dup-fixtures")

    assert DUPLICATE_FIXTURES_HEADLINE in result.stdout.str()
    assert "someclass_samefixture" in result.stdout.str()


def test_fixture_values_not_kept_alive_without_dup_fixtures(pytester):
    pytester.makepyfile(
        """
        import gc
        import weakref

        import pytest


        class Payload:
            pass


        refs = []


        @pytest.fixture()
        def payload():
            obj = Payload()
            refs.append(weakref.ref(obj))
            return obj


        def test_first(payload):
            assert payload is not None

        def test_second(payload):
            gc.collect()
            assert refs[0]() is None, "previous fixture value is still alive"
    """
    )

    result = pytester.runpytest("-p", "no:randomly")

    result.assert_outcomes(passed=2)


@pytest.mark.parametrize(
    "directory",
    (
        "site-packages",
        "dist-packages",
        pytest.param(
            "<string>",
            marks=pytest.mark.skipif(
                sys.platform == "win32",
                reason="Windows does not allow '<' or '>' in file names",
            ),
        ),
    ),
)
def test_should_not_list_fixtures_from_unrelated_directories(
    pytester, message_template, directory
):
    pytester.tmpdir = pytester.mkdir(directory)

    pytester.makepyfile(
        conftest="""
        import pytest


        @pytest.fixture()
        def conftest_fixture():
            return 1
    """
    )

    pytester.makepyfile(
        """
        import pytest


        def test_conftest_fixture():
            assert 1 == 1
    """
    )

    result = pytester.runpytest("--dead-fixtures")

    message = message_template.format("conftest_fixture", f"{directory}/conftest")

    assert message not in result.stdout.str()


def test_dont_list_fixture_used_after_test_which_does_not_use_fixtures(
    pytester, message_template
):
    pytester.makepyfile(
        """
        import pytest


        @pytest.fixture()
        def same_file_fixture():
            return 1

        def test_no_fixture_used():
            assert True

        def test_simple(same_file_fixture):
            assert 1 == same_file_fixture
    """
    )

    result = pytester.runpytest("--dead-fixtures")
    message = message_template.format(
        "same_file_fixture",
        "test_dont_list_fixture_used_after_test_which_does_not_use_fixtures",
    )

    assert message not in result.stdout.str()


def test_doctest_should_not_result_in_false_positive(pytester, message_template):
    pytester.makepyfile(
        """
        import pytest


        @pytest.fixture()
        def same_file_fixture():
            return 1

        def something():
            ''' a doctest in a docstring
            >>> something()
            42
            '''
            return 42

        def test_simple(same_file_fixture):
            assert 1 == same_file_fixture
    """
    )

    result = pytester.runpytest("--dead-fixtures", "--doctest-modules")
    message = message_template.format(
        "same_file_fixture", "test_doctest_should_not_result_in_false_positive"
    )

    assert message not in result.stdout.str()


def test_used_fixture_defs_are_listed_once(pytester):
    pytester.makepyfile(
        """
        import pytest


        @pytest.fixture()
        def some_fixture():
            return 1


        def test_first(some_fixture):
            assert 1 == some_fixture

        def test_second(some_fixture):
            assert 1 == some_fixture
    """
    )
    items, _ = pytester.inline_genitems()

    used = get_used_fixturesdefs(SimpleNamespace(items=items))

    assert [fixturedef.argname for fixturedef in used].count("some_fixture") == 1


def test_dont_list_fixture_used_by_another_fixture(pytester, message_template):
    pytester.makepyfile(
        """
        import pytest


        @pytest.fixture()
        def some_fixture():
            return 1

        @pytest.fixture()
        def a_derived_fixture(some_fixture):
            return some_fixture + 1

        def test_something(a_derived_fixture):
            assert a_derived_fixture == 2
    """
    )

    result = pytester.runpytest("--dead-fixtures")

    for fixture_name in ["some_fixture", "a_derived_fixture"]:
        message = message_template.format(
            fixture_name,
            "test_dont_list_fixture_used_by_another_fixture",
        )
        assert message not in result.stdout.str()


def test_list_derived_fixtures_if_not_used_by_tests(pytester, message_template):
    pytester.makepyfile(
        """
        import pytest


        @pytest.fixture()
        def some_fixture():
            return 1

        @pytest.fixture()
        def a_derived_fixture(some_fixture):
            return some_fixture + 1

        def test_something():
            assert True
    """
    )

    result = pytester.runpytest("--dead-fixtures")

    # although some_fixture is used by a_derived_fixture, since neither are used by a test case,
    # they should be reported.
    for fixture_name in ["some_fixture", "a_derived_fixture"]:
        message = message_template.format(
            fixture_name,
            "test_list_derived_fixtures_if_not_used_by_tests",
        )
        assert message in result.stdout.str()


def test_imported_fixtures(pytester):
    pytester.makepyfile(
        conftest="""
        import pytest

        pytest_plugins = [
            'more_fixtures',
        ]

        @pytest.fixture
        def some_common_fixture():
            return 'ok'
    """
    )
    pytester.makepyfile(
        more_fixtures="""
        import pytest

        @pytest.fixture
        def some_fixture():
            return 1

        @pytest.fixture
        def a_derived_fixture(some_fixture):
            return some_fixture + 1

        @pytest.fixture
        def some_unused_fixture():
            return 'nope'
    """
    )
    pytester.makepyfile(
        """
        import pytest

        def test_some_common_thing(some_common_fixture):
            assert True

        def test_some_derived_thing(a_derived_fixture):
            assert True
    """
    )

    result = pytester.runpytest("--dead-fixtures")

    for fixture_name in ["some_fixture", "a_derived_fixture", "some_common_fixture"]:
        assert fixture_name not in result.stdout.str()

    assert "some_unused_fixture" in result.stdout.str()


def test_parameterized_fixture(pytester):
    # If all fixtures are arranged in conftest file it works as expected
    pytester.makepyfile(
        conftest="""
        import pytest

        @pytest.fixture
        def some_common_fixture():
            return 1

        @pytest.fixture(params=['some_common_fixture'])
        def another_fixture(request)
            fixture_value = request.getfixturevalue(request.param)
            return fixture_value + 1
    """
    )
    pytester.makepyfile(
        """
        def test_a_thing(another_fixture):
            assert another_fixture == 2
    """
    )

    result = pytester.runpytest("--dead-fixtures")

    # Currently these cases are recognized as a false positive, whereas they shouldn't be.
    # Due to the dynamic lookup of the fixture, this is going to be hard to recognize.
    assert "some_common_fixture" not in result.stdout.str()


def test_ignored_unused_fixture(pytester):
    pytester.makepyfile(
        """
        import pytest
        from pytest_deadfixtures import deadfixtures_ignore


        @pytest.fixture()
        @deadfixtures_ignore
        def some_fixture():
            return 1


        def test_simple():
            assert 1 == 1
    """
    )

    result = pytester.runpytest("--dead-fixtures")

    assert "some_fixture" not in result.stdout.str()


def test_list_ignored_unused_fixture_when_flagged(pytester, message_template):
    pytester.makepyfile(
        """
        import pytest
        from pytest_deadfixtures import deadfixtures_ignore


        @pytest.fixture()
        @deadfixtures_ignore
        def some_fixture():
            return 1


        def test_simple():
            assert 1 == 1
    """
    )

    result = pytester.runpytest("--dead-fixtures", "--show-ignored-fixtures")
    message = message_template.format(
        "some_fixture", "test_list_ignored_unused_fixture_when_flagged"
    )
    assert message in result.stdout.str()


def test_parameterized_fixture_complex_objects(pytester):
    pytester.makepyfile(
        conftest="""
        import pytest

        @pytest.fixture
        def some_fixture():
            return 1
        """
    )
    pytester.makepyfile(
        """
        import pytest

        class Trapped:
            def __bool__(self):
                raise ValueError("Object cannot be checked for truthiness")

        class Trap:
            def __eq__(self, other):
                return Trapped()

        @pytest.mark.parametrize('input_value,expected', [(Trap(), 2)])
        def test_a_thing(input_value, expected, some_fixture):
            assert expected == 2
    """
    )

    result = pytester.runpytest("--dead-fixtures")

    assert result.ret == 0, result.stdout.str()


def test_callable_fixtures_are_not_reported_as_duplicates(pytester):
    pytester.makepyfile(
        """
        from collections.abc import Callable

        import pytest


        class A:
            x: int

            def __init__(self, x: int) -> None:
                self.x = x


        class B:
            y: str

            def __init__(self, y: str) -> None:
                self.y = y


        @pytest.fixture
        def factory_A() -> Callable[[], A]:
            def inner() -> A:
                return A(x=1)

            return inner


        @pytest.fixture
        def factory_B() -> Callable[[], B]:
            def inner() -> B:
                return B(y="a")

            return inner


        def test_factories(factory_A: Callable[[], A], factory_B: Callable[[], B]) -> None:
            object_a = factory_A()
            object_b = factory_B()
            assert object_a.x != object_b.y
    """
    )

    result = pytester.runpytest("--dup-fixtures")

    assert DUPLICATE_FIXTURES_HEADLINE not in result.stdout.str()


def test_result_without_dict_is_not_compared_by_dict(pytester):
    pytester.makepyfile(
        """
        import pytest


        class FixtureValue:
            def __init__(self, exposes_dict):
                self.exposes_dict = exposes_dict

            def __getattribute__(self, name):
                if name == "__dict__" and not object.__getattribute__(
                    self, "exposes_dict"
                ):
                    raise AttributeError(name)
                return object.__getattribute__(self, name)


        @pytest.fixture
        def first_value():
            return FixtureValue(True)


        @pytest.fixture
        def second_value():
            return FixtureValue(False)


        def test_first(first_value):
            pass


        def test_second(second_value):
            pass
    """
    )

    result = pytester.runpytest("--dup-fixtures")

    assert result.ret == 0, result.stdout.str()
    assert DUPLICATE_FIXTURES_HEADLINE not in result.stdout.str()


@pytest.mark.parametrize(
    ("use_fixture_in_ok_test", "extra_args", "expected_exit_code"),
    [
        (False, (), pytest.ExitCode.INTERRUPTED),
        (True, (), pytest.ExitCode.INTERRUPTED),
        (False, ("--continue-on-collection-errors",), pytest.ExitCode.TESTS_FAILED),
        (True, ("--continue-on-collection-errors",), pytest.ExitCode.TESTS_FAILED),
    ],
)
def test_collection_error_skips_report_and_returns_pytest_exit_code(
    pytester, use_fixture_in_ok_test, extra_args, expected_exit_code
):
    pytester.makepyfile(
        conftest="""
        import pytest


        @pytest.fixture
        def db():
            return 1
    """,
        test_broken="""
        raise RuntimeError("broken import")


        def test_db(db):
            assert db == 1
    """,
        test_ok=(
            """
            def test_ok(db):
                assert db == 1
            """
            if use_fixture_in_ok_test
            else """
            def test_ok():
                pass
            """
        ),
    )

    result = pytester.runpytest("--dead-fixtures", *extra_args)
    output = result.stdout.str()

    assert result.ret == expected_exit_code
    assert "ERROR collecting test_broken.py" in output
    assert "RuntimeError: broken import" in output
    if "--continue-on-collection-errors" in extra_args:
        assert "Interrupted:" not in output
    else:
        assert "1 error during collection" in output
    assert UNUSED_FIXTURES_FOUND_HEADLINE.split("{count}")[0] not in output
    assert UNUSED_FIXTURES_NOT_FOUND_HEADLINE not in output
    assert "Fixture name: db" not in output


def test_collection_syntax_error_skips_report(pytester):
    pytester.makepyfile(
        conftest="""
        import pytest


        @pytest.fixture
        def db():
            return 1
    """,
        test_syntax_error="""
        def broken(:
            pass
    """,
        test_ok="""
        def test_ok():
            pass
    """,
    )

    result = pytester.runpytest("--dead-fixtures")
    output = result.stdout.str()

    assert result.ret == pytest.ExitCode.INTERRUPTED
    assert "ERROR collecting test_syntax_error.py" in output
    assert "SyntaxError" in output
    assert UNUSED_FIXTURES_FOUND_HEADLINE.split("{count}")[0] not in output
    assert UNUSED_FIXTURES_NOT_FOUND_HEADLINE not in output
    assert "Fixture name: db" not in output


def test_collection_error_in_subdir_conftest_skips_report(pytester):
    pytester.makepyfile(
        conftest="""
        import pytest


        @pytest.fixture
        def db():
            return 1
    """,
        test_ok="""
        def test_ok():
            pass
    """,
    )
    sub = pytester.mkdir("sub")
    (sub / "conftest.py").write_text(
        'raise ImportError("missing dependency")\n',
        encoding="utf-8",
    )
    (sub / "test_sub.py").write_text(
        "def test_sub(db):\n    assert db == 1\n",
        encoding="utf-8",
    )

    result = pytester.runpytest("--dead-fixtures")
    output = result.stdout.str()

    assert result.ret == pytest.ExitCode.INTERRUPTED
    assert "ERROR collecting" in output
    assert "ImportError: missing dependency" in output
    assert UNUSED_FIXTURES_FOUND_HEADLINE.split("{count}")[0] not in output
    assert UNUSED_FIXTURES_NOT_FOUND_HEADLINE not in output
    assert "Fixture name: db" not in output


def test_multiple_collection_errors_report_plural_interrupted_message(pytester):
    pytester.makepyfile(
        conftest="""
        import pytest


        @pytest.fixture
        def db():
            return 1
    """,
        test_broken_one="""
        raise RuntimeError("first failure")
    """,
        test_broken_two="""
        raise RuntimeError("second failure")
    """,
    )

    result = pytester.runpytest("--dead-fixtures")
    output = result.stdout.str()

    assert result.ret == pytest.ExitCode.INTERRUPTED
    assert "ERROR collecting test_broken_one.py" in output
    assert "ERROR collecting test_broken_two.py" in output
    assert "2 errors during collection" in output
    assert UNUSED_FIXTURES_FOUND_HEADLINE.split("{count}")[0] not in output
    assert UNUSED_FIXTURES_NOT_FOUND_HEADLINE not in output
    assert "Fixture name: db" not in output


def test_collection_error_skips_ignored_fixtures_report(pytester):
    pytester.makepyfile(
        conftest="""
        import pytest
        from pytest_deadfixtures import deadfixtures_ignore


        @pytest.fixture
        @deadfixtures_ignore
        def ignored_db():
            return 1
    """,
        test_broken="""
        raise RuntimeError("broken import")
    """,
    )

    result = pytester.runpytest("--dead-fixtures", "--show-ignored-fixtures")
    output = result.stdout.str()

    assert result.ret == pytest.ExitCode.INTERRUPTED
    assert "ERROR collecting test_broken.py" in output
    assert "RuntimeError: broken import" in output
    assert IGNORED_FIXTURES_HEADLINE.split("{count}")[0] not in output
    assert UNUSED_FIXTURES_FOUND_HEADLINE.split("{count}")[0] not in output
    assert UNUSED_FIXTURES_NOT_FOUND_HEADLINE not in output
    assert "Fixture name: ignored_db" not in output


def test_module_level_skip_is_not_treated_as_collection_error(pytester):
    pytester.makepyfile(
        conftest="""
        import pytest


        @pytest.fixture
        def used_fixture():
            return 1


        @pytest.fixture
        def unused_fixture():
            return 2
    """,
        test_skipped="""
        import pytest

        pytest.skip("optional dependency", allow_module_level=True)
    """,
        test_ok="""
        def test_ok(used_fixture):
            assert used_fixture == 1
    """,
    )

    result = pytester.runpytest("--dead-fixtures")
    output = result.stdout.str()

    assert result.ret == EXIT_CODE_ERROR
    assert UNUSED_FIXTURES_FOUND_HEADLINE.format(count=1) in output
    assert "Fixture name: unused_fixture" in output
    assert "Fixture name: used_fixture" not in output


@pytest.mark.parametrize("extra_arg", ["-q", "--dup-fixtures"])
def test_collection_error_with_quiet_or_dup_fixtures_skips_reports(pytester, extra_arg):
    pytester.makepyfile(
        conftest="""
        import pytest


        @pytest.fixture
        def db():
            return 1
    """,
        test_broken="""
        raise RuntimeError("broken import")


        def test_db(db):
            assert db == 1
    """,
        test_ok="""
        def test_ok():
            pass
    """,
    )

    result = pytester.runpytest("--dead-fixtures", extra_arg)
    output = result.stdout.str()

    assert result.ret == pytest.ExitCode.INTERRUPTED
    assert "ERROR collecting test_broken.py" in output
    assert "RuntimeError: broken import" in output
    assert DUPLICATE_FIXTURES_HEADLINE not in output
    assert UNUSED_FIXTURES_FOUND_HEADLINE.split("{count}")[0] not in output
    assert UNUSED_FIXTURES_NOT_FOUND_HEADLINE not in output
    assert "Fixture name: db" not in output


def test_collection_error_with_collect_only_skips_report(pytester):
    pytester.makepyfile(
        conftest="""
        import pytest


        @pytest.fixture
        def db():
            return 1
    """,
        test_broken="""
        raise RuntimeError("broken import")


        def test_db(db):
            assert db == 1
    """,
        test_ok="""
        def test_ok():
            pass
    """,
    )

    result = pytester.runpytest("--dead-fixtures", "--collect-only")
    output = result.stdout.str()

    assert result.ret == pytest.ExitCode.INTERRUPTED
    assert "ERROR collecting test_broken.py" in output
    assert "RuntimeError: broken import" in output
    assert UNUSED_FIXTURES_FOUND_HEADLINE.split("{count}")[0] not in output
    assert UNUSED_FIXTURES_NOT_FOUND_HEADLINE not in output
    assert "Fixture name: db" not in output
