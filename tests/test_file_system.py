import pytest
from algorithms.file_system.allocation import FileSystemSimulator


def test_file_system_init():
    fs = FileSystemSimulator(total_blocks=64)
    assert fs.total_blocks == 64
    assert fs.free_blocks_count == 64
    assert fs.allocated_blocks_count == 0
    assert len(fs.get_bitmap()) == 64
    assert all(b == 0 for b in fs.get_bitmap())


def test_contiguous_allocation():
    fs = FileSystemSimulator(total_blocks=32)
    step = fs.allocate("kernel.bin", 4, "Contiguous")
    assert step.action == "ALLOCATE"
    assert step.file_name == "kernel.bin"
    assert step.affected_blocks == (0, 1, 2, 3)
    assert fs.free_blocks_count == 28
    assert fs.files["kernel.bin"].start_block == 0
    assert fs.files["kernel.bin"].blocks == (0, 1, 2, 3)


def test_linked_allocation():
    fs = FileSystemSimulator(total_blocks=16)
    # allocate file A
    fs.allocate("fileA.txt", 3, "Contiguous")  # blocks 0, 1, 2
    # delete file A block 1 isn't possible directly, but allocate linked file B
    step = fs.allocate("fileB.txt", 3, "Linked")
    assert step.affected_blocks == (3, 4, 5)
    # Check chain links
    assert fs.blocks[3][2] == 4
    assert fs.blocks[4][2] == 5
    assert fs.blocks[5][2] is None


def test_indexed_allocation():
    fs = FileSystemSimulator(total_blocks=16)
    step = fs.allocate("data.db", 3, "Indexed")
    # Needs 1 index block + 3 data blocks = 4 blocks total
    assert len(step.affected_blocks) == 4
    index_block = step.affected_blocks[0]
    data_blocks = step.affected_blocks[1:]
    assert fs.files["data.db"].index_block == index_block
    assert fs.blocks[index_block][1] is True  # is_index_block


def test_delete_file_and_reclaim():
    fs = FileSystemSimulator(total_blocks=16)
    fs.allocate("temp.dat", 4, "Contiguous")
    assert fs.free_blocks_count == 12
    step = fs.delete_file("temp.dat")
    assert step.action == "DELETE"
    assert fs.free_blocks_count == 16
    assert "temp.dat" not in fs.files


def test_external_fragmentation_detection():
    fs = FileSystemSimulator(total_blocks=10)
    fs.allocate("f1", 3, "Contiguous")  # 0, 1, 2
    fs.allocate("f2", 3, "Contiguous")  # 3, 4, 5
    fs.allocate("f3", 3, "Contiguous")  # 6, 7, 8
    # Free f2 (middle hole of size 3: blocks 3, 4, 5. Block 9 is also free.)
    fs.delete_file("f2")
    assert fs.free_blocks_count == 4  # blocks 3, 4, 5, 9
    # Request 4 contiguous blocks: should fail due to external fragmentation
    with pytest.raises(ValueError, match="External fragmentation"):
        fs.allocate("f4", 4, "Contiguous")


def test_defragmentation():
    fs = FileSystemSimulator(total_blocks=10)
    fs.allocate("f1", 2, "Contiguous")  # 0, 1
    fs.allocate("f2", 2, "Contiguous")  # 2, 3
    fs.allocate("f3", 2, "Contiguous")  # 4, 5
    fs.delete_file("f2")  # leaves hole at 2, 3
    assert fs.blocks[2] is None and fs.blocks[3] is None

    # Defragment
    step = fs.defragment()
    assert step.action == "DEFRAGMENT"
    # f1 at 0, 1; f3 compacted to 2, 3
    assert fs.files["f1"].blocks == (0, 1)
    assert fs.files["f3"].blocks == (2, 3)
    assert all(fs.blocks[i] is None for i in range(4, 10))
    # Now 4 contiguous blocks can be allocated
    fs.allocate("f4", 4, "Contiguous")
    assert fs.files["f4"].blocks == (4, 5, 6, 7)
