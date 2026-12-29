"""Passwords that are too weak, and links that somebody guesses."""

from callapi import code_of

from peoplekit import GOOD, Club


def test_a_weak_password_leaves_the_link_open(club: Club) -> None:
    """The words of the person are the first that somebody would try."""
    club.invite()
    token = club.last_token()
    for weak in ("passwordpassword", "pessoa vitor", "vitor@example.org", "abcabcabcabcabc"):
        reply = club.open_link("accept", token=token, password=weak)
        assert (reply.status_code, code_of(reply)) == (422, "easy_to_guess"), weak
    short = "x7$kQ!"
    reply = club.open_link("accept", token=token, password=short)
    assert reply.status_code == 422 and short not in reply.text
    assert club.open_link("accept", token=token, password="ç" * 129).status_code == 422
    assert club.open_link("accept", token=token, password=GOOD).status_code == 204


def test_a_guess_is_slowed_down(club: Club) -> None:
    """Ten tries a minute, and a token has 256 bits."""
    answers = [club.open_link("preview", token=f"guess-{n}").status_code for n in range(12)]
    assert answers == [404] * 10 + [429] * 2
