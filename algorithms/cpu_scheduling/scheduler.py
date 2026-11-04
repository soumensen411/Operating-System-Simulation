from typing import List


def calculate_fcfs_waiting_time(processes: List[int], burst_time: List[int]) -> List[int]:
    """Calculate waiting time for First-Come, First-Served (FCFS) CPU Scheduling."""
    n = len(processes)
    waiting_time = [0] * n
    
    # First process waiting time is 0
    waiting_time[0] = 0
    
    # Calculating waiting time for remaining processes
    for i in range(1, n):
        waiting_time[i] = burst_time[i - 1] + waiting_time[i - 1]
        
    return waiting_time


def test_fcfs_scheduling():
    """Unit test for FCFS CPU Scheduler."""
    processes = [1, 2, 3]
    burst_time = [10, 5, 8]
    
    # Expected waiting times: P1=0, P2=10, P3=10+5=15
    expected_wt = [0, 10, 15]
    
    assert calculate_fcfs_waiting_time(processes, burst_time) == expected_wt