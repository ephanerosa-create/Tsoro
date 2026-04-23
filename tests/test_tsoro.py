from tsoro import RuleConfig, TsoroGame


def test_initial_setup():
    g = TsoroGame(RuleConfig(holes_per_row=8))
    assert g.board[0] == [2] * 8
    assert g.board[1] == [0] * 8
    assert g.board[2] == [0] * 8
    assert g.board[3] == [2] * 8


def test_first_move_relays_and_switches_turn():
    g = TsoroGame(RuleConfig(holes_per_row=7))
    res = g.play_move(0, 0)
    assert res.player == 0
    assert g.current_player == 1


def test_capture_vertical_and_diagonal():
    g = TsoroGame(RuleConfig(holes_per_row=4))
    g.board = [
        [0, 0, 0, 2],
        [0, 0, 0, 0],
        [0, 0, 3, 0],
        [0, 0, 4, 0],
    ]
    g.current_player = 0

    res = g.play_move(0, 3)
    # path from (0,3) with 2 stones -> (1,3), (1,2) ending inner row col2
    assert res.end_hole == (1, 2)
    assert res.captured == 7
    assert g.board[2][2] == 0
    assert g.board[3][2] == 0


def test_single_stone_endgame_rule():
    g = TsoroGame(RuleConfig(holes_per_row=3))
    g.board = [
        [1, 0, 1],
        [1, 1, 0],
        [0, 0, 0],
        [0, 0, 0],
    ]
    g.current_player = 0

    legal = set(g.legal_moves())
    # only starts where next hole is empty
    assert (0, 0) in legal
    assert (0, 2) in legal
    assert (1, 0) not in legal
    assert (1, 1) not in legal


def test_bonus_capture_takes_extra_holes():
    g = TsoroGame(RuleConfig(holes_per_row=4, bonus_capture_holes=1))
    g.board = [
        [0, 0, 0, 2],
        [0, 0, 0, 0],
        [5, 0, 3, 0],
        [0, 6, 4, 0],
    ]
    g.current_player = 0

    res = g.play_move(0, 3)
    # base capture: 3+4, bonus should choose 6
    assert res.captured == 13
