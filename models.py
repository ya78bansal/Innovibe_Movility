class EVServiceData:
    def __init__(self, row):
        self.timestamp = row[0]
        self.vehicle_id = row[1]
        self.battery_voltage = row[2]
        self.brake_condition = row[3]
        self.diagnosis = row[4]
        self.parts_cost = float(row[5])
        self.labor_cost = float(row[6])

    def total_cost(self):
        gst = 0.18 * (self.parts_cost + self.labor_cost)
        return self.parts_cost + self.labor_cost + gst
