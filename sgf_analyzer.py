import subprocess
import os
import time
import re
import tempfile
import threading
import json
from sgfmill import sgf

# Paths
KATAGO_BIN = "../katago/katago-cuda"
MODEL_FILE = "../katago/model.bin.gz"
CONFIG_FILE = "../katago/default_gtp.cfg"

class KataGoAnalyzer:
    def __init__(self):
        self.process = None
        self.lock = threading.Lock()
        self._start_process()

    def _start_process(self):
        cmd = [
            KATAGO_BIN,
            "gtp",
            "-model", MODEL_FILE,
            "-config", CONFIG_FILE,
            "-override-config", "logToStderr=false"
        ]
        
        try:
            self.process = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                universal_newlines=True,
                bufsize=1
            )
        except Exception as e:
            print(f"Failed to start KataGo: {e}")

    def _send(self, cmd):
        if self.process.poll() is not None:
            self._start_process()
            
        try:
            self.process.stdin.write(cmd + "\n")
            self.process.stdin.flush()
        except (BrokenPipeError, OSError):
            self._start_process()
            self.process.stdin.write(cmd + "\n")
            self.process.stdin.flush()

    def _read_response(self, timeout=1.0):
        # Reads until empty line (standard GTP response end)
        import select
        response = ""
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            # Check if there is data to read
            rlist, _, _ = select.select([self.process.stdout], [], [], 0.1)
            if rlist:
                line = self.process.stdout.readline()
                if not line:
                    break
                line = line.strip()
                if line == "":
                    break
                response += line + "\n"
            else:
                # No data yet, continue waiting
                continue
                
        return response.strip()

    def analyze_sgf(self, sgf_content, min_visits=1000, timeout=10.0, player=None, top_n=3):
        import select
        with self.lock:
            # 1. Save SGF
            with tempfile.NamedTemporaryFile(mode='w', suffix='.sgf', delete=False) as tmp:
                tmp.write(sgf_content)
                tmp_path = tmp.name

            try:
                # 2. Load SGF
                self._send(f"loadsgf {tmp_path}")
                resp = self._read_response(timeout=2.0)
                if not resp.startswith("="):
                    print(f"Error loading SGF: {resp}")
                    return []

                # 3. Determine Color
                # If player is explicitly provided (e.g. from UI), use it.
                color = player
                
                if not color:
                    try:
                        game = sgf.Sgf_game.from_string(sgf_content.encode('utf-8'))
                        # Check PL property first
                        root = game.get_root()
                        if root.has_property('PL'):
                            color = root.get('PL')[0]
                        else:
                            # Deduce from last move
                            seq = game.get_main_sequence()
                            if seq:
                                last_node = seq[-1]
                                if last_node.has_property('B'):
                                    color = 'W'
                                elif last_node.has_property('W'):
                                    color = 'B'
                                else:
                                    color = 'B'
                            else:
                                color = 'B'
                    except:
                        color = 'B'

                # 4. Run Analysis
                # Set multipv to ensure we get top N moves
                self._send(f"kata-set-param multipv {min(top_n + 2, 50)}") 
                # Consume response (=)
                self._read_response(timeout=1.0)
                
                print(f"Sending analysis command for {color}...")
                self._send(f"kata-analyze {color} 50")
                
                best_info_line = None
                start_time = time.time()
                lines_read = 0
                found_visits = 0
                
                # Wait loop
                while time.time() - start_time < timeout:
                    rlist, _, _ = select.select([self.process.stdout], [], [], 0.5)
                    if rlist:
                        line = self.process.stdout.readline()
                        if not line: break
                        line = line.strip()
                        
                        if line.startswith("info"):
                            lines_read += 1
                            # Only keep lines that have actual move info (checking for 'winrate')
                            if "winrate" in line:
                                m = re.search(r'visits (\d+)', line)
                                if m:
                                    v = int(m.group(1))
                                    # Always update best line if it has more visits
                                    if v >= found_visits:
                                        best_info_line = line
                                        found_visits = v
                                    
                                    if v >= min_visits:
                                        print(f"Reached target visits: {v}")
                                        break
                    else:
                        continue
                
                print(f"Analysis finished. Lines: {lines_read}. Max Visits: {found_visits}. Captured: {bool(best_info_line)}")
                if best_info_line:
                    print(f"Sample line content: {best_info_line[:50]}...")

                # Stop analysis
                self._send("") # Send empty line to stop

                
                # Drain
                drain_start = time.time()
                while time.time() - drain_start < 1.0:
                    rlist, _, _ = select.select([self.process.stdout], [], [], 0.1)
                    if rlist:
                        line = self.process.stdout.readline()
                        if line.strip().startswith("="):
                             # Found the end, consume empty line
                             self.process.stdout.readline() 
                             break
                        if not line:
                             break
                    else:
                        break # Done draining if no more data
                
                return self._parse_info_line(best_info_line)

            finally:
                if os.path.exists(tmp_path):
                    os.unlink(tmp_path)

    def _parse_info_line(self, line):
        if not line:
            return []
        
        # Line format: info move Q16 visits 5 ... info move D4 visits 5 ...
        # Split by "info move"
        # Since "info move" is the separator, we can replace it with a special char or split regex. 
        
        # Regex split
        parts = re.split(r'info move ', line)
        # parts[0] might be "info" or empty if line starts with "info move"
        
        moves_data = []
        for part in parts:
            if not part.strip(): continue
            if part.strip() == "info": continue # Initial 'info' if not 'info move'
            
            # Now part is "Q16 visits 5 ..."
            # Parse fields
            data = {}
            tokens = part.split()
            
            # First token is the move coord
            data["move"] = tokens[0]
            
            for i in range(1, len(tokens) - 1):
                key = tokens[i]
                val = tokens[i+1]
                
                if key == "visits":
                    data["visits"] = int(val)
                elif key == "winrate":
                    data["winrate"] = float(val)
                elif key == "scoreLead":
                    data["scoreLead"] = float(val)
                elif key == "pv":
                    # PV is the rest of the string usually
                    data["pv"] = " ".join(tokens[i+1:])
                    # No break here because we are splitting by 'info move', so this part only contains one move's info.
                    # But PV consumes the rest?
                    # "info move A ... pv A B C info move B ..."
                    # If we split by "info move", the "pv A B C " will be at the end of this part.
                    # So we are good.
                    pass
            
            moves_data.append(data)

        # Sort by visits
        moves_data.sort(key=lambda x: x.get("visits", 0), reverse=True)
        return moves_data

# Global instance
analyzer = KataGoAnalyzer()

def get_top_moves(sgf_content, top_n=3, player=None):
    moves = analyzer.analyze_sgf(sgf_content, player=player, top_n=top_n)
    return moves[:top_n]
