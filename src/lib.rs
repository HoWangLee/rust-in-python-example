use pyo3::exceptions::PyOverflowError;
use pyo3::prelude::*;

/// Sum 1^2 + 2^2 + ... + n^2 in Rust.
///
/// This is deliberately coarse-grained: Python makes one call and Rust
/// does the whole loop, so FFI overhead is negligible. The GIL is
/// released while computing, so other Python threads can run.
#[pyfunction]
fn sum_squares(py: Python<'_>, n: u64) -> PyResult<u64> {
    py.allow_threads(|| {
        let mut total: u64 = 0;
        for i in 1..=n {
            let square = i
                .checked_mul(i)
                .ok_or_else(|| PyOverflowError::new_err("result exceeds u64"))?;
            total = total
                .checked_add(square)
                .ok_or_else(|| PyOverflowError::new_err("result exceeds u64"))?;
        }
        Ok(total)
    })
}

#[pymodule]
fn _rust_demo(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(sum_squares, m)?)?;
    Ok(())
}
