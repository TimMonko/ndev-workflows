"""Tests for elide_string."""

from __future__ import annotations

import pytest

from ndev_workflows.widgets._elide import elide_string


class TestElideString:
    """Tests for elide_string function."""

    def test_short_string_unchanged(self) -> None:
        """Test that short strings are not modified."""
        assert elide_string('short', 10) == 'short'
        assert elide_string('short', 6) == 'short'

    def test_exact_length_unchanged(self) -> None:
        """Test that strings at max length are not modified."""
        assert elide_string('exactly15chars', 15) == 'exactly15chars'

    def test_middle_elision(self) -> None:
        """Test middle elision (default)."""
        assert elide_string('thisisaverylongstring', 10) == 'thi...ing'
        assert elide_string('thisisaverylongstring', 15) == 'thisis...string'

    def test_start_elision(self) -> None:
        """Test start elision."""
        assert (
            elide_string('thisisaverylongstring', 10, 'start') == '...gstring'
        )

    def test_end_elision(self) -> None:
        """Test end elision."""
        assert elide_string('thisisaverylongstring', 10, 'end') == 'thisisa...'

    def test_very_small_max_length(self) -> None:
        """Test with max_length <= 5 truncates without ellipsis."""
        assert elide_string('thisisaverylongstring', 3) == 'thi'
        assert elide_string('thisisaverylongstring', 5) == 'thisi'

    def test_invalid_location(self) -> None:
        """Test that invalid location raises ValueError."""
        with pytest.raises(
            ValueError,
            match='Invalid location. Must be "start", "middle", or "end".',
        ):
            elide_string('thisisaverylongstring', 10, 'invalid')

    def test_edge_cases(self) -> None:
        """Test edge cases."""
        assert elide_string('', 10) == ''
        assert elide_string('a', 1) == 'a'
        assert elide_string('ab', 1) == 'a'
