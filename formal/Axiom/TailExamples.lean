module

public import Axiom.Coverage

@[expose] public section
set_option autoImplicit false
set_option maxRecDepth 4096
set_option maxHeartbeats 2000000
namespace Axiom.Binomial.Tests

theorem cp_zero : check 10 0 10 0 1 100 (2^112) (2^24) = true ∧
    tail 10 0 10 0 = 10^10 := by decide +kernel

theorem zero_reject : check 10 1 9 0 1 100 (2^112) (2^24) = false := by decide +kernel

theorem one_reject : check 10 10 0 10 99 100 (2^112) (2^24) = false := by decide +kernel

theorem mode_tie : mode 5 1 1 = 3 ∧ mass 5 1 1 2 = mass 5 1 1 3 := by decide +kernel

theorem early_accept : classify 8 1 1 8 1 100 (2^112) (2^24) = .accept := by decide +kernel

theorem early_reject : classify 8 1 1 1 1 100 (2^112) (2^24) = .reject := by decide +kernel

theorem reflected_equality : classify 4 1 1 2 11 16 (2^112) (2^24) = .exactSum ∧
    check 4 1 1 2 11 16 (2^112) (2^24) = true := by decide +kernel

theorem direct_equality : classify 4 1 1 3 5 16 (2^112) (2^24) = .exactSum ∧
    check 4 1 1 3 5 16 (2^112) (2^24) = true := by decide +kernel

theorem immediate_cut : classify 5 1 1 3 49 100 1 1 = .exactSum ∧
    check 5 1 1 3 49 100 1 1 = false := by decide +kernel

theorem grid_neighbours :
    check 1 4999999999 5000000001 1 1 2 (2^112) (2^24) = true ∧
    check 1 5000000000 5000000000 1 1 2 (2^112) (2^24) = true ∧
    check 1 5000000001 4999999999 1 1 2 (2^112) (2^24) = false := by decide +kernel

end Axiom.Binomial.Tests
