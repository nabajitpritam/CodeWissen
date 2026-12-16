from ledger import record
from pricing import total

def invoice(items):
    return record(total(items))
