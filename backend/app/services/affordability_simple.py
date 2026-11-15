"""Simple test file"""
from dataclasses import dataclass

@dataclass
class TestResult:
    value: str

def test_func() -> TestResult:
    """Test function."""
    return TestResult("hello")

if __name__ == "__main__":
    print(test_func().value)