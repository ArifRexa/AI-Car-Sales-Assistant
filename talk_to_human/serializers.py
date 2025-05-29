from rest_framework import serializers

from technical_assistance.serializers import CustomerSerializer
from .models import TalkToHumanBookings, Department, DepartmentEmployee
from django.db import transaction

# class ChatRequestSerializer(serializers.Serializer):
#     message = serializers.CharField(required=True)
#     customer_email = serializers.EmailField(
#         required=False, allow_blank=True, allow_null=True
#     )
#     dealer_id = serializers.CharField(required=True)


class ChatRequestSerializer(serializers.Serializer):
    message = serializers.CharField(required=True)
    customer_email = serializers.EmailField(
        required=False, allow_blank=True, allow_null=True
    )
    dealer_id = serializers.IntegerField(required=True)  # Changed to IntegerField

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
        extra_kwargs = {
            'id': {'read_only': True, 'required': False},
            'name': {'required': False},
            'routing_type': {'required': False},
            'phone_number': {'required': False},
        }

    def validate_phone_number(self, value):
        # Convert numeric input to string
        if isinstance(value, (int, float)):
            value = str(int(value))
        # Basic phone number format validation
        import re
        if value and not re.match(r'^\+?\d{10,15}$', value):
            raise serializers.ValidationError("Invalid phone number format. Must be 10-15 digits, optionally starting with '+'.")
        return value

    def validate(self, attrs):
        # Ensure unique phone number per department
        department = self.context.get('department')
        phone_number = attrs.get('phone_number')
        if department and phone_number:
            query = DepartmentEmployee.objects.filter(department=department, phone_number=phone_number)
            if self.instance:
                query = query.exclude(id=self.instance.id)
            if query.exists():
                raise serializers.ValidationError({"phone_number": "Phone number already exists in this department."})
        return attrs

class DepartmentSerializer(serializers.ModelSerializer):
    employees = DepartmentEmployeeSerializer(many=True, required=False)

    class Meta:
        model = Department
        fields = [
            "id",
            "department_name",
            "department_email",
            "employees",
        ]

    def validate(self, attrs):
        # No longer require dealer for creation
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        employees_data = validated_data.pop('employees', [])
        dealer = validated_data.pop('dealer', None)  # Dealer is optional
        
        department = Department.objects.create(dealer=dealer, **validated_data)
        
        for employee_data in employees_data:
            serializer = DepartmentEmployeeSerializer(data=employee_data, context={'department': department})
            serializer.is_valid(raise_exception=True)
            serializer.save(department=department)
        
        return department

    @transaction.atomic
    def update(self, instance, validated_data):
        employees_data = validated_data.pop('employees', None)
        
        # Update department fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        # Handle employees if provided
        if employees_data is not None:
            existing_employees = {emp.id: emp for emp in instance.employees.all()}
            provided_ids = set()

            for employee_data in employees_data:
                employee_id = employee_data.get('id')
                if employee_id and employee_id in existing_employees:
                    # Update existing employee
                    employee = existing_employees[employee_id]
                    serializer = DepartmentEmployeeSerializer(
                        employee,
                        data=employee_data,
                        partial=True,
                        context={'department': instance}
                    )
                    serializer.is_valid(raise_exception=True)
                    serializer.save()
                    provided_ids.add(employee_id)
                else:
                    # Create new employee
                    serializer = DepartmentEmployeeSerializer(data=employee_data, context={'department': instance})
                    serializer.is_valid(raise_exception=True)
                    serializer.save(department=instance)

            # Delete employees not included in the provided data
            for emp_id, emp in existing_employees.items():
                if emp_id not in provided_ids:
                    emp.delete()

        return instance


class TalkToHumanBookingsSerializer(serializers.ModelSerializer):
    department = DepartmentSerializer(read_only=True)
    dealer = serializers.StringRelatedField(read_only=True)
    # customer = serializers.StringRelatedField(read_only=True)
    customer = CustomerSerializer(read_only=True)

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


class TalkToHumanBookingsUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = TalkToHumanBookings
        fields = ['is_talked']