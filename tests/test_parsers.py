"""Tests for data parsers."""
import pytest
import tempfile
from pathlib import Path

from data.parsers.lobster import parse_lobster_file, LobsterMessage, EventType


class TestLobsterParser:
    def test_parse_new_order(self):
        """Parse a new order message."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            f.write("34200.123456,1,12345,100,1000000,1\n")
            f.flush()
            
            messages = list(parse_lobster_file(f.name))
        
        assert len(messages) == 1
        msg = messages[0]
        assert msg.event_type == EventType.NEW_ORDER
        assert msg.order_id == 12345
        assert msg.size == 100
        assert msg.price == 1000000
        assert msg.direction == 1
        assert msg.is_buy is True
    
    def test_parse_cancel(self):
        """Parse a cancellation message."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            f.write("34200.5,3,99999,50,1005000,-1\n")
            f.flush()
            
            messages = list(parse_lobster_file(f.name))
        
        msg = messages[0]
        assert msg.event_type == EventType.TOTAL_CANCEL
        assert msg.is_buy is False
    
    def test_parse_execution(self):
        """Parse an execution message."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            f.write("34201.0,4,11111,25,999500,1\n")
            f.flush()
            
            messages = list(parse_lobster_file(f.name))
        
        msg = messages[0]
        assert msg.event_type == EventType.EXECUTE_VISIBLE
        assert msg.size == 25
    
    def test_parse_multiple_messages(self):
        """Parse file with multiple messages."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            f.write("34200.0,1,1,100,1000000,1\n")
            f.write("34200.1,1,2,200,1001000,-1\n")
            f.write("34200.2,4,1,50,1000000,1\n")
            f.write("34200.3,3,2,200,1001000,-1\n")
            f.flush()
            
            messages = list(parse_lobster_file(f.name))
        
        assert len(messages) == 4
        assert messages[0].event_type == EventType.NEW_ORDER
        assert messages[1].event_type == EventType.NEW_ORDER
        assert messages[2].event_type == EventType.EXECUTE_VISIBLE
        assert messages[3].event_type == EventType.TOTAL_CANCEL
    
    def test_skip_empty_lines(self):
        """Parser skips empty lines."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            f.write("34200.0,1,1,100,1000000,1\n")
            f.write("\n")
            f.write("34200.1,1,2,100,1000000,-1\n")
            f.flush()
            
            messages = list(parse_lobster_file(f.name))
        
        assert len(messages) == 2
    
    def test_invalid_line_raises(self):
        """Parser raises on malformed data."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            f.write("bad,data\n")
            f.flush()
            
            with pytest.raises(ValueError):
                list(parse_lobster_file(f.name))