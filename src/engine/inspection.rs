use h3o::{CellIndex, DirectedEdgeIndex, Resolution, VertexIndex};
use polars::prelude::*;

use super::utils::{cast_u64_to_dtype, map_cells, map_index_lists, map_indices};

/// A valid H3 index of any kind: cell, directed edge, or vertex.
struct AnyIndex {
    value: u64,
    resolution: Resolution,
}

impl TryFrom<u64> for AnyIndex {
    type Error = ();

    fn try_from(value: u64) -> Result<Self, Self::Error> {
        CellIndex::try_from(value)
            .or_else(|_| DirectedEdgeIndex::try_from(value).map(|edge| edge.origin()))
            .or_else(|_| VertexIndex::try_from(value).map(|vertex| vertex.owner()))
            .map(|cell| Self {
                value,
                resolution: cell.resolution(),
            })
            .map_err(|_| ())
    }
}

pub fn get_resolution(index_series: &Series) -> PolarsResult<Series> {
    map_indices::<AnyIndex, UInt32Type, _, _>(index_series, "h3 index", |index| {
        index.map(|index| u32::from(u8::from(index.resolution)))
    })
}

pub fn str_to_int(cell_series: &Series) -> PolarsResult<Series> {
    cell_series.str()?;
    map_indices::<AnyIndex, UInt64Type, _, _>(cell_series, "h3 index", |index| {
        index.map(|index| index.value)
    })
}

pub fn int_to_str(cell_series: &Series) -> PolarsResult<Series> {
    if !matches!(cell_series.dtype(), DataType::UInt64 | DataType::Int64) {
        polars_bail!(ComputeError: "Expected UInt64 or Int64, got: {:?}", cell_series.dtype());
    }
    let values = map_indices::<AnyIndex, UInt64Type, _, _>(cell_series, "h3 index", |index| {
        index.map(|index| index.value)
    })?;
    cast_u64_to_dtype(
        &DataType::UInt64,
        Some(&DataType::String),
        values.u64()?.clone(),
    )
}

pub fn is_valid_cell(cell_series: &Series) -> PolarsResult<Series> {
    map_cells::<BooleanType, _, _>(cell_series, |cell| Some(cell.is_some()))
}

pub fn is_pentagon(cell_series: &Series) -> PolarsResult<Series> {
    map_cells::<BooleanType, _, _>(cell_series, |cell| {
        Some(cell.is_some_and(|idx| idx.is_pentagon()))
    })
}

#[allow(non_snake_case)]
pub fn is_res_class_III(cell_series: &Series) -> PolarsResult<Series> {
    map_cells::<BooleanType, _, _>(cell_series, |cell| {
        Some(cell.is_some_and(|idx| idx.resolution().is_class3()))
    })
}

pub fn get_icosahedron_faces(cell_series: &Series) -> PolarsResult<Series> {
    map_index_lists::<CellIndex, Int64Type, _>(cell_series, "h3 cell", 2, 1024, |idx, builder| {
        builder.append_values_iter(idx.icosahedron_faces().iter().map(|f| u8::from(f) as i64));
    })
}
