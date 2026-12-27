use std::collections::BTreeMap;

use super::lifetime::Lifetimes;
use super::lower::AllocationError::{self, Interference, InvalidPlan};

pub(super) struct Layout {
    pub starts: BTreeMap<usize, usize>,
    pub words: usize,
}

impl Layout {
    pub fn assign(model: &Lifetimes) -> Result<Self, AllocationError> {
        let mut earlier = BTreeMap::<usize, Vec<usize>>::new();
        for &(other, current) in &model.coexist {
            earlier.entry(current).or_default().push(other);
        }
        let mut starts = BTreeMap::new();
        let mut words = 0;
        for (&id, &len) in &model.lengths {
            let mut occupied = Vec::new();
            for other in earlier.get(&id).into_iter().flatten() {
                let start = *starts.get(other).ok_or(InvalidPlan)?;
                let size = model.lengths.get(other).ok_or(InvalidPlan)?;
                occupied.push((start, start + size));
            }
            occupied.sort_unstable();
            let mut candidate = 0;
            for (start, end) in occupied {
                if candidate + len <= start {
                    break;
                }
                candidate = candidate.max(end);
            }
            words = words.max(candidate + len);
            starts.insert(id, candidate);
        }
        let layout = Self { starts, words };
        layout.verify(model)?;
        Ok(layout)
    }

    pub fn verify(&self, model: &Lifetimes) -> Result<(), AllocationError> {
        if self.starts.len() != model.lengths.len() {
            return Err(InvalidPlan);
        }
        let mut intervals = BTreeMap::new();
        for (&key, &len) in &model.lengths {
            let start = *self.starts.get(&key).ok_or(InvalidPlan)?;
            let end = start.checked_add(len).ok_or(InvalidPlan)?;
            if len == 0 || end > self.words {
                return Err(InvalidPlan);
            }
            intervals.insert(key, (start, end));
        }
        for &(left, right) in &model.coexist {
            let &(a, a_end) = intervals.get(&left).ok_or(InvalidPlan)?;
            let &(b, b_end) = intervals.get(&right).ok_or(InvalidPlan)?;
            if a < b_end && b < a_end {
                return Err(Interference);
            }
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn model() -> Lifetimes {
        Lifetimes {
            lengths: [(10, 24), (34, 16), (50, 8)].into(),
            coexist: [(10, 34), (34, 50)].into(),
        }
    }

    #[test]
    fn overlapping_lifetimes_cannot_share_even_a_tail() {
        let bad = Layout {
            starts: [(10, 0), (34, 23), (50, 0)].into(),
            words: 40,
        };
        assert_eq!(bad.verify(&model()), Err(Interference));
    }

    #[test]
    fn interval_must_fit_the_reserved_pool() {
        let bad = Layout {
            starts: [(10, 0), (34, 24), (50, 0)].into(),
            words: 39,
        };
        assert_eq!(bad.verify(&model()), Err(InvalidPlan));
    }

    #[test]
    fn reuses_storage_for_disjoint_lifetimes_of_different_sizes() {
        let layout = Layout::assign(&model()).unwrap();
        assert_eq!(layout.starts[&10], layout.starts[&50]);
        assert_eq!(layout.words, 40);
    }
}
