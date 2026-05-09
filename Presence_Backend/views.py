from django.http import request, HttpResponse

def trial(request):
    return HttpResponse("Thank you for using")