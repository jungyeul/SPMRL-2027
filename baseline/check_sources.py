"""Verify the exact frozen Stanza model source without loading model weights."""
from baseline.paths import verify_runtime_source
if __name__=='__main__':
 verify_runtime_source()
 print('All frozen Stanza source hashes match.')
