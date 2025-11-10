from django.shortcuts import render

# Create your views here.
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .utils.parser import parse_csv

@api_view(['POST'])
def upload_csv(request):
    csv_file = request.FILES.get('file')
    if not csv_file:
        return Response({"error": "No file uploaded"}, status=400)
    
    try:
        parsed_data = parse_csv(csv_file)
        return Response({"status": "success", "data": parsed_data})
    except Exception as e:
        return Response({"error": str(e)}, status=500)

@api_view(['POST'])
def analyze_transactions(request):
    # Placeholder — will later use AI model (TensorFlow Lite)
    data = request.data.get('transactions', [])
    total = sum([t["amount"] for t in data if "amount" in t])
    return Response({
        "total": total,
        "transactions": data
    })
