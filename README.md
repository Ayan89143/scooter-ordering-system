# Electric scooter ordering system

A Python terminal app for pricing scooter orders, saving receipts and reviewing sales. It runs offline using SQLite and the Python standard library.

The first version of this project calculated a single order and wrote a text summary. This version keeps the same three models and four customer types, adds a searchable order history by ID and separates pricing from user input. The upgrade and tests were developed with AI assistance.

## Try an order

Use Python 3.10 or newer. From the folder containing `scooter.py`, run:

```sh
python scooter.py
```

1. Choose **1** for a new order. Leave the name blank to use the demo customer.
2. Choose **1** for a private customer.
3. Enter **1**, **0**, **0** for the three quantities.
4. Check the preview below, then press **y** to save.

| Item | Amount |
| --- | ---: |
| Electric kick scooter | £199.99 |
| Delivery | £10.00 |
| VAT | £42.00 |
| **Total** | **£251.99** |

Choose **2** to reopen a saved receipt by ID, **3** for a sales report grouped by customer type or **4** to exit. The report includes delivery, discounts and charges in the order value.

## Pricing rules

| Model | Price | Delivery per scooter |
| --- | ---: | ---: |
| Electric kick | £199.99 | £10.00 |
| Foldable electric | £499.99 | £10.00 |
| Off-road | £1,000.99 | £12.00 |

| Customer | Discount on 21 or more scooters | Extra charge |
| --- | --- | --- |
| Private | 10% | 20% VAT after discount |
| UK company | None | 20% VAT |
| Overseas company | None | 10% handling |
| UK charity | 10% | None |

Quantities across all models count towards the discount. The calculation includes delivery before applying percentages. All amounts use whole pennies, rounding each adjustment to the nearest penny with halves rounded up. These rates are examples from the project brief for a simulated shop.

## Code and tests

- [pricing.py](pricing.py) holds prices and calculates an itemised quote without reading input or writing files.
- [scooter.py](scooter.py) handles the menu, validates input and saves each confirmed order. The saved receipt keeps the original prices even if the catalogue changes.
- [test_scooter.py](test_scooter.py) checks pricing, invalid orders, cancellation, sales totals and receipt recovery after restarting. Tests use temporary storage.

```sh
python -m unittest -v
```

A useful boundary case is a charity buying electric kick scooters. At 20 units the total is £4,199.80. At 21 it falls to £3,968.81 because the discount applies to the whole order.

## Local data

Use fictional details only. Pressing Enter at the name prompt skips the address and phone fields. The app makes no payments and sends no orders. It stores the database and readable text receipts in `ScooterDemoData` in your home folder, outside the project. Keep that folder private. There is no need to share it to run the project.
