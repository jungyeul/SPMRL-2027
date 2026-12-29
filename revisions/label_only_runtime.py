"""Keep learned arity-specific roots reachable in label-only BU decoding."""
from contextlib import contextmanager
from unittest.mock import patch

POLICY = 'preserve-learned-root-arity-v1'

@contextmanager
def preserve_root_reachability():
    """Reject a reduction that leaves too few possible children for any root.

    No parameters, actions, brackets, or supplied POS labels are added. With
    a learned unary root this is identical to the native legality check.
    """
    from stanza.models.constituency.parse_transitions import Reduce
    original = Reduce.is_legal

    def legal(action, state, model):
        if not original(action, state, model):
            return False
        if action.label[0] in model.root_labels:
            return True
        inventory = getattr(model, 'transitions', None)
        if inventory is None:
            return True  # The source oracle verifier uses a symbolic model.
        minimum = getattr(model, '_label_only_min_root_arity', None)
        if minimum is None:
            roots = [a.arity for a in inventory
                     if isinstance(a, Reduce) and a.label[0] in model.root_labels]
            if not roots:
                raise ValueError('The learned BU inventory contains no root reduction')
            minimum = min(roots)
            model._label_only_min_root_arity = minimum
        remaining = state.sentence_length - state.word_position
        possible_children = state.num_constituents() - action.arity + 1 + remaining
        return possible_children >= minimum

    with patch.object(Reduce, 'is_legal', legal):
        yield
