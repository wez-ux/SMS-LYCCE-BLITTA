import datetime
import json
import os

import requests
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.core.files.storage import FileSystemStorage
from django.http import HttpResponse, HttpResponseRedirect
from django.shortcuts import render
from django.urls import reverse

from student_management_app.EmailBackEnd import EmailBackEnd
from student_management_app.models import CustomUser, Classes, SessionYearModel
from student_management_system import settings


def etablissement_logo(request):
    """
    Logo de l'établissement configuré (accessible sans connexion,
    pour la page de connexion). Repli sur un logo neutre.
    """
    from django.http import FileResponse, Http404
    from student_management_app.models import Etablissement
    try:
        chemin = Etablissement.get_solo().logo_path
    except Exception:
        from django.contrib.staticfiles import finders
        chemin = finders.find(Etablissement.LOGO_PAR_DEFAUT)
    if not chemin or not os.path.exists(chemin):
        raise Http404("Logo introuvable")
    response = FileResponse(open(chemin, 'rb'))
    response['Cache-Control'] = 'no-cache'
    return response


def fermer_archive_annee(request):
    """
    Fin de consultation d'une archive : remet la base de l'année en cours.
    Accessible sans connexion (depuis la page de connexion) : les comptes et mots
    de passe d'une ancienne archive peuvent être différents des actuels.
    """
    from django.shortcuts import redirect
    from student_management_app import archives_annees
    if request.method != 'POST':
        return redirect('show_login')
    if archives_annees.mode_archive():
        u = request.user if request.user.is_authenticated else None
        nom = (u.email if u else 'page de connexion')
        try:
            archives_annees.fermer_archive(nom)
            messages.success(request, "Retour à l'année en cours effectué. Reconnectez-vous avec votre compte habituel.")
        except Exception as e:
            messages.error(request, f"Retour impossible : {e}")
    from django.contrib.auth import logout as _logout
    _logout(request)
    return redirect('show_login')


def showDemoPage(request):
    return render(request,"demo.html")

def ShowLoginPage(request):
    return render(request,"login_page.html")

def doLogin(request):
    if request.method!="POST":
        return HttpResponse("<h2>Method Not Allowed</h2>")
    else:
        # captcha_token=request.POST.get("g-recaptcha-response")
        # cap_url="https://www.google.com/recaptcha/api/siteverify"
        # cap_secret="6LeWtqUZAAAAANlv3se4uw5WAg-p0X61CJjHPxKT"
        # cap_data={"secret":cap_secret,"response":captcha_token}
        # cap_server_response=requests.post(url=cap_url,data=cap_data)
        # cap_json=json.loads(cap_server_response.text)

        # if cap_json['success']==False:
        #     messages.error(request,"Invalid Captcha Try Again")
        #     return HttpResponseRedirect("/")

        user=EmailBackEnd.authenticate(request,username=request.POST.get("email"),password=request.POST.get("password"))
        if user!=None:
            login(request,user)
            if user.user_type=="1":
                return HttpResponseRedirect('/admin_home')
            elif user.user_type=="2":
                return HttpResponseRedirect(reverse("professeur_home"))
            elif user.user_type=="3":
                return HttpResponseRedirect(reverse("student_home"))
            elif user.user_type=="4":
                return HttpResponseRedirect(reverse("professeur_home"))
            elif user.user_type=="5":
                return HttpResponseRedirect(reverse("professeur_home"))
            elif user.user_type=="6":
                return HttpResponseRedirect(reverse("professeur_home"))
            elif user.user_type=="7":
                return HttpResponseRedirect(reverse("professeur_home"))
            elif user.user_type=="8":
                return HttpResponseRedirect(reverse("professeur_home"))
            else:
                return HttpResponseRedirect(reverse("student_home"))
        else:
            messages.error(request,"Invalid Login Details")
            return HttpResponseRedirect("/")


def GetUserDetails(request):
    if request.user!=None:
        return HttpResponse("User : "+request.user.email+" usertype : "+str(request.user.user_type))
    else:
        return HttpResponse("Please Login First")

def logout_user(request):
    logout(request)
    return HttpResponseRedirect("/")

def showFirebaseJS(request):
    data='importScripts("https://www.gstatic.com/firebasejs/7.14.6/firebase-app.js");' \
         'importScripts("https://www.gstatic.com/firebasejs/7.14.6/firebase-messaging.js"); ' \
         'var firebaseConfig = {' \
         '        apiKey: "YOUR_API_KEY",' \
         '        authDomain: "FIREBASE_AUTH_URL",' \
         '        databaseURL: "FIREBASE_DATABASE_URL",' \
         '        projectId: "FIREBASE_PROJECT_ID",' \
         '        storageBucket: "FIREBASE_STORAGE_BUCKET_URL",' \
         '        messagingSenderId: "FIREBASE_SENDER_ID",' \
         '        appId: "FIREBASE_APP_ID",' \
         '        measurementId: "FIREBASE_MEASUREMENT_ID"' \
         ' };' \
         'firebase.initializeApp(firebaseConfig);' \
         'const messaging=firebase.messaging();' \
         'messaging.setBackgroundMessageHandler(function (payload) {' \
         '    console.log(payload);' \
         '    const notification=JSON.parse(payload);' \
         '    const notificationOption={' \
         '        body:notification.body,' \
         '        icon:notification.icon' \
         '    };' \
         '    return self.registration.showNotification(payload.notification.title,notificationOption);' \
         '});'

    return HttpResponse(data,content_type="text/javascript")

def Testurl(request):
    return HttpResponse("Ok")

def signup_admin(request):
    return render(request,"signup_admin_page.html")

def signup_student(request):
    classes=Classes.objects.all()
    session_years=SessionYearModel.objects.all()
    return render(request,"signup_student_page.html",{"classes":classes,"session_years":session_years})

def signup_professeur(request):
    return render(request,"signup_professeur_page.html")

def do_admin_signup(request):
    username=request.POST.get("username")
    email=request.POST.get("email")
    password=request.POST.get("password")

    try:
        user=CustomUser.objects.create_user(username=username,password=password,email=email,user_type=1)
        user.save()
        messages.success(request,"Successfully Created Admin")
        return HttpResponseRedirect(reverse("show_login"))
    except:
        messages.error(request,"Failed to Create Admin")
        return HttpResponseRedirect(reverse("show_login"))

def do_professeur_signup(request):
    username=request.POST.get("username")
    email=request.POST.get("email")
    password=request.POST.get("password")
    address=request.POST.get("address")

    try:
        user=CustomUser.objects.create_user(username=username,password=password,email=email,user_type=2)
        user.professeurs.address=address
        user.save()
        messages.success(request,"Successfully Created Professeur")
        return HttpResponseRedirect(reverse("show_login"))
    except:
        messages.error(request,"Failed to Create Professeur")
        return HttpResponseRedirect(reverse("show_login"))

def do_signup_student(request):
    first_name = request.POST.get("first_name")
    last_name = request.POST.get("last_name")
    username = request.POST.get("username")
    email = request.POST.get("email")
    password = request.POST.get("password")
    address = request.POST.get("address")
    session_year_id = request.POST.get("session_year")
    classe_id = request.POST.get("classe")
    sex = request.POST.get("sex")

    profile_pic = request.FILES['profile_pic']
    fs = FileSystemStorage()
    filename = fs.save(profile_pic.name, profile_pic)
    profile_pic_url = fs.url(filename)

    #try:
    user = CustomUser.objects.create_user(username=username, password=password, email=email, last_name=last_name,
                                          first_name=first_name, user_type=3)
    user.students.address = address
    classe_obj = Classes.objects.get(id=classe_id)
    user.students.classe_id = classe_obj
    session_year = SessionYearModel.objects.get(id=session_year_id)
    user.students.session_year_id = session_year
    user.students.gender = sex
    user.students.profile_pic = profile_pic_url
    user.save()
    messages.success(request, "Successfully Added Student")
    return HttpResponseRedirect(reverse("show_login"))
    #except:
     #   messages.error(request, "Failed to Add Student")
      #  return HttpResponseRedirect(reverse("show_login"))