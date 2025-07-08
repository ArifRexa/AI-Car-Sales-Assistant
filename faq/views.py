from django.shortcuts import render
from . import serializers, models
from rest_framework.views import APIView
from rest_framework.response import Response
from drf_yasg.utils import swagger_auto_schema
from authentication.permissions import IsDealer
from rest_framework.generics import GenericAPIView
from rest_framework import status, parsers, renderers
from utils.faq.data_processing import store_data_to_vector_store


class UploadFAQFileView(GenericAPIView):
    parser_classes = (
        parsers.FormParser,
        parsers.MultiPartParser,
        parsers.FileUploadParser,
    )

    renderer_classes = (renderers.JSONRenderer,)
    serializer_class = serializers.FAQFileUploadSerializer
    permission_classes = [IsDealer]

    @swagger_auto_schema(tags=["FAQ API's"])
    def post(self, request, *args, **kwargs):
        user = request.user
        if not user.is_authenticated:
            return Response(
                {"error": "User must be authenticated to upload inventory file."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        serializer = self.serializer_class(data=request.data)
        if serializer.is_valid(raise_exception=True):
            data = serializer.validated_data
            file = data["faq_file"]

            # Save the file to the database
            if file.name.split(".")[-1].lower() in ["csv", "pdf", "txt", "docx"]:
                # Upload file to the database

                if user.user_type == "dealer" and user.dealer_details is not None:
                    file_obj = models.FAQFile.objects.create(
                        faq_file=file, dealer=user.dealer_details
                    )

                    # dealer folder name, so that we can separate the dealer vector store data folder wise.
                    dealer_folder_name = f"dealer_{user.dealer_details.id}"
                    store_data_to_vector_store(
                        file_obj.faq_file.path, dealer_folder_name
                    )

                else:
                    # file_obj = models.FAQFile.objects.create(faq_file=file)
                    # store_data_to_vector_store(file_obj.faq_file.path)
                    return Response(
                        {"error": "You have no permission to upload faq files"},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

            else:
                return Response(
                    {
                        "error": "Invalid file extension. Only csv, docx, pdf, txt files are allowed."
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            file_obj.is_embedded = True
            file_obj.save()

            return Response(
                {"message": "File uploaded successfully."},
                status=status.HTTP_201_CREATED,
            )
        return Response(
            {"error": serializer.errors},
            status=status.HTTP_400_BAD_REQUEST,
        )

class FAQFileListView(GenericAPIView):
    renderer_classes = (renderers.JSONRenderer,)
    serializer_class = serializers.FAQFileUploadSerializer
    permission_classes = [IsDealer]

    @swagger_auto_schema(tags=["FAQ API's"])
    def get(self, request, *args, **kwargs):
        user = request.user
        if not user.is_authenticated:
            return Response(
                {"error": "User must be authenticated to view FAQ files."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if user.user_type == "dealer" and user.dealer_details is not None:
            faq_files = models.FAQFile.objects.filter(dealer=user.dealer_details)
        else:
            faq_files = models.FAQFile.objects.all()

        serializer = self.serializer_class(faq_files, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class UpdateFAQFileView(GenericAPIView):
    parser_classes = (
        parsers.FormParser,
        parsers.MultiPartParser,
        parsers.FileUploadParser,
    )

    renderer_classes = (renderers.JSONRenderer,)
    serializer_class = serializers.FAQFileUploadSerializer
    permission_classes = [IsDealer]
    

    @swagger_auto_schema(tags=["FAQ API's"])
    def patch(self, request, *args, **kwargs):
        user = request.user
        if not user.is_authenticated:
            return Response(
                {"error": "User must be authenticated to update FAQ file."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        try:
            faq_file = models.FAQFile.objects.get(id=kwargs["faq_file_id"])
        except models.FAQFile.DoesNotExist:
            return Response(
                {"error": "FAQ file not found."}, status=status.HTTP_404_NOT_FOUND
            )

        if faq_file.dealer != user.dealer_details:
            return Response(
                {"error": "You do not have permission to update this FAQ file."},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = self.serializer_class(faq_file, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    

class DeleteFAQFileView(APIView):
    renderer_classes = (renderers.JSONRenderer,)
    permission_classes = [IsDealer]

    @swagger_auto_schema(tags=["FAQ API's"])
    def delete(self, request, *args, **kwargs):
        user = request.user
        if not user.is_authenticated:
            return Response(
                {"error": "User must be authenticated to delete FAQ file."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        try:
            faq_file = models.FAQFile.objects.get(id=kwargs["file_id"])
        except models.FAQFile.DoesNotExist:
            return Response(
                {"error": "FAQ file not found."}, status=status.HTTP_404_NOT_FOUND
            )

        if faq_file.dealer != user.dealer_details:
            return Response(
                {"error": "You do not have permission to delete this FAQ file."},
                status=status.HTTP_403_FORBIDDEN,
            )

        faq_file.delete()
        return Response(
            {"message": "FAQ file deleted successfully."}, status=status.HTTP_204_NO_CONTENT
        )