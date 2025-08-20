# sharing_calculator.py
from collections import defaultdict

def calculate_shared_costs(extracted_data: dict, assignments: list):
    """
    Menghitung total biaya untuk setiap orang dengan metode Ground Truth.
    Total akhir yang dibayar (`total_amount` dari HARGA JUAL) didistribusikan secara proporsional
    berdasarkan total belanja bersih per orang (dari TOTAL BELANJA).
    """
    items = extracted_data.get('items', [])
    if not items or not assignments:
        return {"error": "No items or assignments provided for calculation."}

    person_net_item_costs = defaultdict(float)
    
    # Langkah 1: Hitung total belanja bersih (setelah diskon per-item) untuk setiap orang.
    for assignment in assignments:
        item_index = assignment.get('item_index')
        owners = assignment.get('owners')

        if item_index is None or not isinstance(item_index, int) or item_index >= len(items):
            return {"error": f"Invalid item_index found: {item_index}"}
        if not owners or not isinstance(owners, list) or len(owners) == 0:
            return {"error": f"Invalid or empty owners for item_index: {item_index}"}

        item = items[item_index]
        item_price = item.get('total_price', 0)
        
        cost_per_sharer = item_price / len(owners)
        for person in owners:
            clean_name = person.strip().title()
            if clean_name:
                person_net_item_costs[clean_name] += cost_per_sharer

    # Langkah 2: Dapatkan angka-angka kunci dari struk.
    # Total belanja bersih (subtotal) digunakan sebagai dasar proporsi.
    proportional_base = sum(person_net_item_costs.values())
    # Total akhir yang dibayar adalah "Ground Truth".
    final_total_paid = extracted_data.get('total_amount', 0)

    person_totals = defaultdict(lambda: {
        "items_cost_net": 0, 
        "adjustment_share": 0, # PPN + penyesuaian lain
        "total_due": 0
    })

    # Langkah 3: Distribusikan total akhir yang dibayar secara proporsional.
    if proportional_base > 0:
        for person, net_cost in person_net_item_costs.items():
            # Hitung proporsi (persentase) tagihan orang ini.
            proportion = net_cost / proportional_base
            
            # Total tagihan orang ini adalah proporsinya dari total akhir yang dibayar.
            total_due = proportion * final_total_paid
            
            # Hitung "biaya tambahan/pengurangan" (PPN + penyesuaian lain) untuk transparansi.
            adjustment_share = total_due - net_cost
            
            person_totals[person] = {
                "items_cost_net": net_cost,
                "adjustment_share": adjustment_share,
                "total_due": total_due
            }

    # Langkah 4: Siapkan ringkasan akhir.
    calculated_total = sum(p['total_due'] for p in person_totals.values())
    summary = {
        "original_receipt_total_paid": final_total_paid,
        "proportional_base_subtotal": proportional_base,
        "calculated_total": calculated_total,
        "breakdown": dict(person_totals)
    }
    
    return summary