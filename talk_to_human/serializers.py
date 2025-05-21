from rest_framework import serializers
from .models import TalkToHumanBookings, Department, DepartmentEmployee


class ChatRequestSerializer(serializers.Serializer):
    message = serializers.CharField(required=True)
    customer_email = serializers.EmailField(
        required=False, allow_blank=True, allow_null=True
    )
    dealer_id = serializers.CharField(required=True)


class ChatResponseSerializer(serializers.Serializer):
    session_id = serializers.CharField(
        help_text="The session ID assigned to this chat.", required=False
    )
    response = serializers.CharField(
        help_text="The assistant's response to the message."
    )
    booking_id = serializers.IntegerField(
        help_text="The ID of the created booking.", required=False
    )


# class DepartmentSerializer(serializers.ModelSerializer):
#     class Meta:
#         model = Department
#         fields = [
#             "id",
#             "department_name",
#             "department_email",
#             "department_phone_number",
#         ]


class DepartmentEmployeeSerializer(serializers.ModelSerializer):
    class Meta:
        model = DepartmentEmployee
        fields = ['id', 'name', 'routing_type', 'phone_number']

class DepartmentSerializer(serializers.ModelSerializer):
    employees = DepartmentEmployeeSerializer(many=True, read_only=False, required=False)

    class Meta:
        model = Department
        fields = [
            "id",
            "department_name",
            "department_email",
            # "department_phone_number",
            "employees",
        ]

    def create(self, validated_data):
        employees_data = validated_data.pop('employees', [])
        dealer = validated_data.pop('dealer', None)
        department = Department.objects.create(dealer=dealer, **validated_data)
        
        for employee_data in employees_data:
            DepartmentEmployee.objects.create(department=department, **employee_data)
        
        return department

    def update(self, instance, validated_data):
        employees_data = validated_data.pop('employees', None)
        
        # Update department fields
        instance.department_name = validated_data.get('department_name', instance.department_name)
        instance.department_email = validated_data.get('department_email', instance.department_email)
        # instance.department_phone_number = validated_data.get('department_phone_number', instance.department_phone_number)
        instance.save()

        # Handle employees update
        if employees_data is not None:
            # Delete existing employees if new data is provided
            instance.employees.all().delete()
            for employee_data in employees_data:
                DepartmentEmployee.objects.create(department=instance, **employee_data)
        
        return instance


class TalkToHumanBookingsSerializer(serializers.ModelSerializer):
    department = DepartmentSerializer(read_only=True)
    dealer = serializers.StringRelatedField(read_only=True)
    customer = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = TalkToHumanBookings
        fields = [
            "id",
            "dealer",
            "customer",
            "preferred_date_time",
            "department",
            "is_talked",
            "created_at",
        ]
