import h3
import polars as pl
import pytest

import polars_h3 as plh3

ORIGIN = h3.latlng_to_cell(37.77, -122.42, 7)
CELLS = [
    ORIGIN,
    h3.grid_ring(ORIGIN, 1)[0],
    h3.grid_ring(ORIGIN, 2)[0],
    h3.grid_ring(ORIGIN, 3)[0],
]
LATS = [10.0, 20.0, 30.0, 40.0]
IJ = [h3.cell_to_local_ij(ORIGIN, cell) for cell in CELLS]


def edge_or_none(origin: str, destination: str) -> int | None:
    if not h3.are_neighbor_cells(origin, destination):
        return None
    return h3.str_to_int(h3.cells_to_directed_edge(origin, destination))


@pytest.mark.parametrize("engine", ["in-memory", "streaming"])
@pytest.mark.parametrize(
    ("expr", "expected"),
    [
        pytest.param(
            plh3.grid_distance("cell", pl.lit(ORIGIN)), [0, 1, 2, 3], id="distance"
        ),
        pytest.param(
            plh3.grid_distance(pl.lit(ORIGIN), "cell"),
            [0, 1, 2, 3],
            id="distance_literal_first",
        ),
        pytest.param(
            plh3.grid_path_cells("cell", pl.lit(ORIGIN)).list.len(),
            [1, 2, 3, 4],
            id="path",
        ),
        pytest.param(
            plh3.grid_disk(pl.lit(ORIGIN), "k").list.len(), [1, 7, 19, 37], id="disk"
        ),
        pytest.param(
            plh3.grid_ring(pl.lit(ORIGIN), "k").list.len(), [1, 6, 12, 18], id="ring"
        ),
        pytest.param(
            plh3.are_neighbor_cells("cell", pl.lit(ORIGIN)),
            [False, True, False, False],
            id="neighbors",
        ),
        pytest.param(
            plh3.cells_to_directed_edge("cell", pl.lit(ORIGIN)),
            [edge_or_none(cell, ORIGIN) for cell in CELLS],
            id="edge",
        ),
        pytest.param(
            plh3.cell_to_local_ij("cell", pl.lit(ORIGIN)),
            [list(ij) for ij in IJ],
            id="local_ij",
        ),
        pytest.param(
            plh3.local_ij_to_cell(pl.lit(ORIGIN), "i", "j"),
            [h3.str_to_int(cell) for cell in CELLS],
            id="ij_to_cell",
        ),
        pytest.param(
            plh3.latlng_to_cell("lat", pl.lit(5.0), 7, return_dtype=pl.Utf8),
            [h3.latlng_to_cell(lat, 5.0, 7) for lat in LATS],
            id="latlng",
        ),
        pytest.param(
            plh3.child_pos_to_cell(pl.lit(ORIGIN), "pos", 8),
            [h3.child_pos_to_cell(ORIGIN, 8, pos) for pos in range(4)],
            id="child_pos",
        ),
    ],
)
def test_literals_apply_to_every_row(expr, expected, engine):
    df = pl.DataFrame(
        {
            "cell": CELLS,
            "k": [0, 1, 2, 3],
            "i": [i for i, _ in IJ],
            "j": [j for _, j in IJ],
            "lat": LATS,
            "pos": pl.Series([0, 1, 2, 3], dtype=pl.UInt64),
        }
    )
    result = df.lazy().with_columns(result=expr).collect(engine=engine)
    assert result["result"].to_list() == expected


def test_literal_with_empty_column():
    df = pl.DataFrame({"cell": []}, schema={"cell": pl.String})
    assert df.select(plh3.grid_distance("cell", pl.lit(ORIGIN))).height == 0
