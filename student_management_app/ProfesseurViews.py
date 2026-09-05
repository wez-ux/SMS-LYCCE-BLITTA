import json
from datetime import datetime
from uuid import uuid4

import requests
from django.contrib import messages
from django.contrib.auth.models import User
from django.core.files.storage import FileSystemStorage
from django.http import HttpResponse, HttpResponseRedirect, JsonResponse, FileResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.db.models import Count, Avg, Max, Min, Q
from django.db.models import OuterRef, Subquery, Exists, Value
from django.db.models.functions import Coalesce, Cast
from django.db.models import IntegerField, DecimalField, CharField, DateField, PositiveIntegerField
from decimal import Decimal
from django.conf import settings
from django.core.files.storage import default_storage
import os


from django.contrib import messages
from django.core import serializers
from django.forms import model_to_dict
from django.http import HttpResponse, JsonResponse, HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt

from student_management_app.models import Matieres, Note, Periode, SessionYearModel, Students, Attendance, AttendanceReport, \
    LeaveReportProfesseur, Professeurs, FeedBackProfesseurs, CustomUser, Classes, NotificationProfesseurs, StudentResult, OnlineClassRoom


def professeur_home(request):
    #For Fetch All Student Under Professeur
    matieres=Matieres.objects.filter(professeur_id=request.user.id)
    classe_id_list=[]
    for matiere in matieres:
        classe=Classes.objects.get(id=matiere.classe_id.id)
        classe_id_list.append(classe.id)

    final_classe=[]
    #removing Duplicate Classe ID
    for classe_id in classe_id_list:
        if classe_id not in final_classe:
            final_classe.append(classe_id)

    students_count=Students.objects.filter(classe_id__in=final_classe).count()

    #Fetch All Attendance Count
    attendance_count=Attendance.objects.filter(matiere_id__in=matieres).count()

    #Fetch All Approve Leave
    professeur=Professeurs.objects.get(admin=request.user.id)
    leave_count=LeaveReportProfesseur.objects.filter(professeur_id=professeur.id,leave_status=1).count()
    matiere_count=matieres.count()

    #Fetch Attendance Data by Matiere
    matiere_list=[]
    attendance_list=[]
    for matiere in matieres:
        attendance_count1=Attendance.objects.filter(matiere_id=matiere.id).count()
        matiere_list.append(matiere.matiere_name)
        attendance_list.append(attendance_count1)

    students_attendance=Students.objects.filter(classe_id__in=final_classe)
    student_list=[]
    student_list_attendance_present=[]
    student_list_attendance_absent=[]
    for student in students_attendance:
        attendance_present_count=AttendanceReport.objects.filter(status=True,student_id=student.id).count()
        attendance_absent_count=AttendanceReport.objects.filter(status=False,student_id=student.id).count()
        student_list.append(student.admin.username)
        student_list_attendance_present.append(attendance_present_count)
        student_list_attendance_absent.append(attendance_absent_count)

    return render(request,"professeur_template/professeur_home_template.html",{"students_count":students_count,"attendance_count":attendance_count,"leave_count":leave_count,"matiere_count":matiere_count,"matiere_list":matiere_list,"attendance_list":attendance_list,"student_list":student_list,"present_list":student_list_attendance_present,"absent_list":student_list_attendance_absent})


def choose_Classe_To_Add_Notes(request):
    try:
        # Récupérer l'objet Professeur via la relation OneToOneField
        professeur = Professeurs.objects.get(admin=request.user)
        professeur_id = professeur.id
        
        print("professeur id : ", professeur_id)
        
        # Filtrer les classes qui ont au moins une matière enseignée par ce professeur
        classes = Classes.objects.filter(
            matieres__professeur_id=professeur_id
        ).distinct()
        
    except Professeurs.DoesNotExist:
        # Gérer le cas où l'utilisateur n'est pas un professeur
        classes = Classes.objects.none()
        print("Utilisateur n'est pas un professeur")
    
    return render(request, "professeur_template/choose_Classe_To_Add_Notes.html", {"classes": classes})


def choose_Classe_To_View_Notes(request):
    try:
        # Récupérer l'objet Professeur via la relation OneToOneField
        professeur = Professeurs.objects.get(admin=request.user)
        professeur_id = professeur.id
        
        print("professeur id : ", professeur_id)
        
        # Filtrer les classes qui ont au moins une matière enseignée par ce professeur
        classes = Classes.objects.filter(
            matieres__professeur_id=professeur_id
        ).distinct()
        
    except Professeurs.DoesNotExist:
        # Gérer le cas où l'utilisateur n'est pas un professeur
        classes = Classes.objects.none()
        print("Utilisateur n'est pas un professeur")
    
    return render(request, "professeur_template/choose_Classe_To_View_Notes.html", {"classes": classes})


def choose_Classe_To_View_Results(request):
    classes = Classes.objects.filter(professeur_id=request.user.id)
    return render(request,"professeur_template/choose_Classe_To_View_Results.html",{"classes":classes})

def add_note(request, classe_id):
    classe = get_object_or_404(Classes, pk=classe_id)
    
    # Récupérer le professeur connecté
    try:
        professeur = Professeurs.objects.get(admin=request.user)
        
        # Filtrer seulement les matières que ce professeur enseigne dans cette classe
        matieres = Matieres.objects.filter(classe_id=classe, professeur_id=professeur)
        
    except Professeurs.DoesNotExist:
        matieres = Matieres.objects.none()
        messages.error(request, "Profil professeur non trouvé")
    
    annee_scolaire = SessionYearModel.get_current_session()
    eleves = Students.objects.filter(classe_id=classe, annee_scolaire=annee_scolaire).order_by("admin__first_name")
    trimestres = Periode.objects.filter(annee_scolaire=annee_scolaire)

    # récupérer le trimestre choisi depuis GET ou POST
    trimestre_id = request.GET.get("trimestre") or request.POST.get("trimestre")
    trimestre = None
    if trimestre_id:
        trimestre = Periode.objects.get(id=trimestre_id)

    if request.method == "POST":
        trimestre_id = request.POST.get("trimestre")
        matiere_id = request.POST.get("matiere")
        
        # Vérifier que la matière appartient bien au professeur
        try:
            matiere = Matieres.objects.get(pk=matiere_id, professeur_id=professeur)
        except Matieres.DoesNotExist:
            messages.error(request, "Matière non autorisée")
            return redirect('add_note', classe_id=classe_id)
        
        # Récupérer l'instance du trimestre
        trimestre = Periode.objects.get(id=trimestre_id)
        numero_matiere = request.POST.get('numero_matiere')
        if numero_matiere:
            numero_matiere = numero_matiere
        elif numero_matiere == '':
            numero_matiere = 1
        
        existing_note = Note.objects.filter(
            matiere=matiere,
            trimestre=trimestre  # Utiliser l'instance du trimestre ici
        ).first()

        if existing_note:
            messages.error(request, f"Une note existe déjà pour {matiere.matiere_name} pour ce trimestre.")
        else:
            # Créer toutes les notes d'abord
            notes_created = []
            for eleve in eleves:
                evaluation_classe = request.POST.get(f"evaluation_classe_{eleve.id}")
                devoir = request.POST.get(f"devoir_{eleve.id}")
                composition = request.POST.get(f"composition_{eleve.id}")
                
                coefficient_matiere = matiere.coefficient
            
                note = Note.objects.create(
                    eleve=eleve,
                    matiere=matiere,
                    coefficient=coefficient_matiere,
                    numero_matiere=numero_matiere,
                    evaluation_classe=evaluation_classe,
                    devoir=devoir,
                    composition=composition,
                    trimestre=trimestre  
                )
                notes_created.append(note)
                
                # Calculer la moyenne de la matière
                note.calculer_moyenne_matiere()

                # Attribuer le rang dans la matière
                note.attribuer_rang_matiere()
            
            # Un seul message de succès après avoir créé toutes les notes
            messages.success(request, f"Les notes de {matiere.matiere_name} ont été ajoutées avec succès pour {len(notes_created)} élèves!")
            
        # Mettre à jour l'état des matières (seulement celles du professeur)
        for matiere in matieres:
            matiere.possede_deja_notes = Note.objects.filter(matiere=matiere, trimestre=trimestre).exists()

        # Effectuer les calculs de moyenne trimestrielle et annuelle
        for eleve in eleves:
            # Calculer la moyenne trimestrielle pour l'élève
            eleve.calculer_moyenne_par_periode(trimestre)

            # Attribuer le rang trimestriel
            eleve.attribuer_rang_par_periode(trimestre)

            # Calculer la moyenne annuelle pour l'élève
            eleve.calculer_moyenne_annuelle(annee_scolaire)

            # Attribuer le rang annuel
            eleve.attribuer_rang_annuel(annee_scolaire)
    
    # marquer les matières avec des notes déjà existantes (seulement celles du professeur)
    if trimestre:
        for matiere in matieres:
            matiere.possede_deja_notes = Note.objects.filter(matiere=matiere, trimestre=trimestre).exists()

    return render(request, 'professeur_template/Add_note.html', {
        'classe': classe, 
        'eleves': eleves, 
        'matieres': matieres, 
        'trimestres': trimestres, 
        'selected_trimestre_id': trimestre_id,
        'selected_trimestre': trimestre,  
    })


def create_note(request, eleve_id):
    eleve = get_object_or_404(Students, pk=eleve_id)
    matiere_id = request.GET.get('matiere')
    trimestre_id = request.GET.get('trimestre')
    classe_id = eleve.classe_id.id  # Extraire l'identifiant de la classe

    # Vérifier si 'matiere_id' et 'trimestre_id' sont présents dans la requête
    if not matiere_id or not trimestre_id:
        messages.error(request, "Matière ou trimestre manquant.")
        return redirect('view_note', classe_id=classe_id)

    # Utiliser get_object_or_404 pour la matière
    matiere = get_object_or_404(Matieres, id=matiere_id)
    coefficient_matiere = matiere.coefficient

    if request.method == 'POST':
        evaluation_classe = request.POST.get('evaluation_classe')
        devoir = request.POST.get('devoir')
        composition = request.POST.get('composition')

        note = Note.objects.create(
            eleve=eleve,
            matiere=matiere,
            trimestre_id=trimestre_id,
            coefficient=coefficient_matiere,
            evaluation_classe=evaluation_classe,
            devoir=devoir,
            composition=composition
        )
        # Calculer la moyenne de la matière
        note.calculer_moyenne_matiere()

        # Attribuer le rang dans la matière
        note.attribuer_rang_matiere()
        remplir_rang_matiere()


        messages.success(request, "La note a été ajoutée avec succès.")
        return redirect('view_note', classe_id=classe_id)

    return redirect('view_note', classe_id=classe_id)

def remplir_rang_matiere():
    # Récupérer toutes les notes
    notes = Note.objects.all()

    for note in notes:
        # Vérifier si le champ rang_matiere est vide
        if note.rang_matiere is None:
            # Calculer et attribuer le rang
            note.attribuer_rang_matiere()
            note.save()

def attribuer_rang_matiere(matiere, trimestre):
    # Récupérer les notes pour la matière et le trimestre donnés
    notes = Note.objects.filter(matiere=matiere, trimestre=trimestre).order_by('-moyenne_matiere')
    
    rang = 1
    for note in notes:
        note.rang_matiere = rang
        note.save()
        rang += 1

def view_note(request, classe_id):
    classe = get_object_or_404(Classes, pk=classe_id)
    annee_scolaire = SessionYearModel.get_current_session()
    eleves = Students.objects.filter(classe_id=classe, annee_scolaire=annee_scolaire).order_by("admin__first_name")
    trimestres = Periode.objects.filter(annee_scolaire=annee_scolaire)

    # Récupérer le professeur connecté
    try:
        professeur = Professeurs.objects.get(admin=request.user)
        
        # Filtrer seulement les matières que ce professeur enseigne dans cette classe
        matieres = Matieres.objects.filter(classe_id=classe, professeur_id=professeur)
        
    except Professeurs.DoesNotExist:
        matieres = Matieres.objects.none()
        messages.error(request, "Profil professeur non trouvé")

    matiere_id = request.GET.get('matiere', None)
    if matiere_id:
        matiere_selected = get_object_or_404(Matieres, pk=matiere_id)
    else:
        matiere_selected = matieres.first()

    trimestre_id = request.GET.get('trimestre', None)
    if trimestre_id:
        trimestre_selected = get_object_or_404(Periode, pk=trimestre_id)
    else:
        trimestre_selected = Periode.objects.filter(annee_scolaire=annee_scolaire).first()

    for matiere in matieres:
        matiere.possede_deja_notes = Note.objects.filter(matiere=matiere, trimestre=trimestre_selected).exists()

    # Calculer les rangs avant l'annotation des élèves
    attribuer_rang_matiere(matiere_selected, trimestre_selected)

    # Subquery pour obtenir les notes
    notes_subquery = Note.objects.filter(
        matiere=matiere_selected,
        trimestre=trimestre_selected,
        eleve_id=OuterRef('pk')
    ).values('id', 'evaluation_classe', 'devoir', 'composition', 'moyenne_matiere', 'rang_matiere')[:1]

    # Annotation des élèves avec leurs notes
    eleves = eleves.annotate(
        note_id=Subquery(notes_subquery.values('id')),
        evaluation_classe=Coalesce(Subquery(notes_subquery.values('evaluation_classe')), Cast(0, output_field=DecimalField())),
        devoir=Coalesce(Subquery(notes_subquery.values('devoir')), Cast(0, output_field=DecimalField())),
        composition=Coalesce(Subquery(notes_subquery.values('composition')), Cast(0, output_field=DecimalField())),
        moyenne_matiere=Coalesce(Subquery(notes_subquery.values('moyenne_matiere')), Cast(0, output_field=DecimalField())),
        rang_matiere=Coalesce(Subquery(notes_subquery.values('rang_matiere')), Cast(0, output_field=IntegerField()))
    )
    notes = Note.objects.filter(trimestre=trimestre_selected, matiere=matiere_selected)

    return render(request, 'professeur_template/view_note.html', {
        'classe': classe,
        'eleves': eleves,
        'matieres': matieres,
        'matiere_selected': matiere_selected,
        'trimestres': trimestres,
        'trimestre_selected': trimestre_selected,
        'notes': notes,
    })


def professeur_take_attendance(request):
    matieres=Matieres.objects.filter(professeur_id=request.user.id)
    session_years=SessionYearModel.objects.all()
    return render(request,"professeur_template/professeur_take_attendance.html",{"matieres":matieres,"session_years":session_years})

@csrf_exempt
def get_students(request):
    matiere_id=request.POST.get("matiere")
    session_year=request.POST.get("session_year")

    matiere=Matieres.objects.get(id=matiere_id)
    session_model=SessionYearModel.objects.get(id=session_year)
    students=Students.objects.filter(classe_id=matiere.classe_id,session_year_id=session_model)
    list_data=[]

    for student in students:
        data_small={"id":student.admin.id,"name":student.admin.first_name+" "+student.admin.last_name}
        list_data.append(data_small)
    return JsonResponse(json.dumps(list_data),content_type="application/json",safe=False)

@csrf_exempt
def save_attendance_data(request):
    student_ids=request.POST.get("student_ids")
    matiere_id=request.POST.get("matiere_id")
    attendance_date=request.POST.get("attendance_date")
    session_year_id=request.POST.get("session_year_id")

    matiere_model=Matieres.objects.get(id=matiere_id)
    session_model=SessionYearModel.objects.get(id=session_year_id)
    json_sstudent=json.loads(student_ids)
    #print(data[0]['id'])


    try:
        attendance=Attendance(matiere_id=matiere_model,attendance_date=attendance_date,session_year_id=session_model)
        attendance.save()

        for stud in json_sstudent:
             student=Students.objects.get(admin=stud['id'])
             attendance_report=AttendanceReport(student_id=student,attendance_id=attendance,status=stud['status'])
             attendance_report.save()
        return HttpResponse("OK")
    except:
        return HttpResponse("ERR")

def professeur_update_attendance(request):
    matieres=Matieres.objects.filter(professeur_id=request.user.id)
    session_year_id=SessionYearModel.objects.all()
    return render(request,"professeur_template/professeur_update_attendance.html",{"matieres":matieres,"session_year_id":session_year_id})

@csrf_exempt
def get_attendance_dates(request):
    matiere=request.POST.get("matiere")
    session_year_id=request.POST.get("session_year_id")
    matiere_obj=Matieres.objects.get(id=matiere)
    session_year_obj=SessionYearModel.objects.get(id=session_year_id)
    attendance=Attendance.objects.filter(matiere_id=matiere_obj,session_year_id=session_year_obj)
    attendance_obj=[]
    for attendance_single in attendance:
        data={"id":attendance_single.id,"attendance_date":str(attendance_single.attendance_date),"session_year_id":attendance_single.session_year_id.id}
        attendance_obj.append(data)

    return JsonResponse(json.dumps(attendance_obj),safe=False)

@csrf_exempt
def get_attendance_student(request):
    attendance_date=request.POST.get("attendance_date")
    attendance=Attendance.objects.get(id=attendance_date)

    attendance_data=AttendanceReport.objects.filter(attendance_id=attendance)
    list_data=[]

    for student in attendance_data:
        data_small={"id":student.student_id.admin.id,"name":student.student_id.admin.first_name+" "+student.student_id.admin.last_name,"status":student.status}
        list_data.append(data_small)
    return JsonResponse(json.dumps(list_data),content_type="application/json",safe=False)

@csrf_exempt
def save_updateattendance_data(request):
    student_ids=request.POST.get("student_ids")
    attendance_date=request.POST.get("attendance_date")
    attendance=Attendance.objects.get(id=attendance_date)

    json_sstudent=json.loads(student_ids)


    try:
        for stud in json_sstudent:
             student=Students.objects.get(admin=stud['id'])
             attendance_report=AttendanceReport.objects.get(student_id=student,attendance_id=attendance)
             attendance_report.status=stud['status']
             attendance_report.save()
        return HttpResponse("OK")
    except:
        return HttpResponse("ERR")

def professeur_apply_leave(request):
    professeur_obj = Professeurs.objects.get(admin=request.user.id)
    leave_data=LeaveReportProfesseur.objects.filter(professeur_id=professeur_obj)
    return render(request,"professeur_template/professeur_apply_leave.html",{"leave_data":leave_data})

def professeur_apply_leave_save(request):
    if request.method!="POST":
        return HttpResponseRedirect(reverse("professeur_apply_leave"))
    else:
        leave_date=request.POST.get("leave_date")
        leave_msg=request.POST.get("leave_msg")

        professeur_obj=Professeurs.objects.get(admin=request.user.id)
        try:
            leave_report=LeaveReportProfesseur(professeur_id=professeur_obj,leave_date=leave_date,leave_message=leave_msg,leave_status=0)
            leave_report.save()
            messages.success(request, "Successfully Applied for Leave")
            return HttpResponseRedirect(reverse("professeur_apply_leave"))
        except:
            messages.error(request, "Failed To Apply for Leave")
            return HttpResponseRedirect(reverse("professeur_apply_leave"))


def professeur_feedback(request):
    professeur_id=Professeurs.objects.get(admin=request.user.id)
    feedback_data=FeedBackProfesseurs.objects.filter(professeur_id=professeur_id)
    return render(request,"professeur_template/professeur_feedback.html",{"feedback_data":feedback_data})

def professeur_feedback_save(request):
    if request.method!="POST":
        return HttpResponseRedirect(reverse("professeur_feedback_save"))
    else:
        feedback_msg=request.POST.get("feedback_msg")

        professeur_obj=Professeurs.objects.get(admin=request.user.id)
        try:
            feedback=FeedBackProfesseurs(professeur_id=professeur_obj,feedback=feedback_msg,feedback_reply="")
            feedback.save()
            messages.success(request, "Successfully Sent Feedback")
            return HttpResponseRedirect(reverse("professeur_feedback"))
        except:
            messages.error(request, "Failed To Send Feedback")
            return HttpResponseRedirect(reverse("professeur_feedback"))

def professeur_profile(request):
    user=CustomUser.objects.get(id=request.user.id)
    professeur=Professeurs.objects.get(admin=user)
    return render(request,"professeur_template/professeur_profile.html",{"user":user,"professeur":professeur})

def professeur_profile_save(request):
    if request.method!="POST":
        return HttpResponseRedirect(reverse("professeur_profile"))
    else:
        first_name=request.POST.get("first_name")
        last_name=request.POST.get("last_name")
        address=request.POST.get("address")
        password=request.POST.get("password")
        try:
            customuser=CustomUser.objects.get(id=request.user.id)
            customuser.first_name=first_name
            customuser.last_name=last_name
            if password!=None and password!="":
                customuser.set_password(password)
            customuser.save()

            professeur=Professeurs.objects.get(admin=customuser.id)
            professeur.address=address
            professeur.save()
            messages.success(request, "Successfully Updated Profile")
            return HttpResponseRedirect(reverse("professeur_profile"))
        except:
            messages.error(request, "Failed to Update Profile")
            return HttpResponseRedirect(reverse("professeur_profile"))

@csrf_exempt
def professeur_fcmtoken_save(request):
    token=request.POST.get("token")
    try:
        professeur=Professeurs.objects.get(admin=request.user.id)
        professeur.fcm_token=token
        professeur.save()
        return HttpResponse("True")
    except:
        return HttpResponse("False")

def professeur_all_notification(request):
    professeur=Professeurs.objects.get(admin=request.user.id)
    notifications=NotificationProfesseurs.objects.filter(professeur_id=professeur.id)
    return render(request,"professeur_template/all_notification.html",{"notifications":notifications})

def professeur_add_result(request):
    matieres=Matieres.objects.filter(professeur_id=request.user.id)
    print(matieres)
    session_years=SessionYearModel.objects.all()
    return render(request,"professeur_template/professeur_add_result.html",{"matieres":matieres,"session_years":session_years})

def save_student_result(request):
    if request.method!='POST':
        return HttpResponseRedirect('professeur_add_result')
    student_admin_id=request.POST.get('student_list')
    assignment_marks=request.POST.get('assignment_marks')
    exam_marks=request.POST.get('exam_marks')
    matiere_id=request.POST.get('matiere')


    student_obj=Students.objects.get(admin=student_admin_id)
    matiere_obj=Matieres.objects.get(id=matiere_id)

    try:
        check_exist=StudentResult.objects.filter(matiere_id=matiere_obj,student_id=student_obj).exists()
        if check_exist:
            result=StudentResult.objects.get(matiere_id=matiere_obj,student_id=student_obj)
            result.matiere_assignment_marks=assignment_marks
            result.matiere_exam_marks=exam_marks
            result.save()
            messages.success(request, "Successfully Updated Result")
            return HttpResponseRedirect(reverse("professeur_add_result"))
        else:
            result=StudentResult(student_id=student_obj,matiere_id=matiere_obj,matiere_exam_marks=exam_marks,matiere_assignment_marks=assignment_marks)
            result.save()
            messages.success(request, "Successfully Added Result")
            return HttpResponseRedirect(reverse("professeur_add_result"))
    except:
        messages.error(request, "Failed to Add Result")
        return HttpResponseRedirect(reverse("professeur_add_result"))

@csrf_exempt
def fetch_result_student(request):
    matiere_id=request.POST.get('matiere_id')
    student_id=request.POST.get('student_id')
    student_obj=Students.objects.get(admin=student_id)
    result=StudentResult.objects.filter(student_id=student_obj.id,matiere_id=matiere_id).exists()
    if result:
        result=StudentResult.objects.get(student_id=student_obj.id,matiere_id=matiere_id)
        result_data={"exam_marks":result.matiere_exam_marks,"assign_marks":result.matiere_assignment_marks}
        return HttpResponse(json.dumps(result_data))
    else:
        return HttpResponse("False")

def start_live_classroom(request):
    matieres=Matieres.objects.filter(professeur_id=request.user.id)
    session_years=SessionYearModel.objects.all()
    return render(request,"professeur_template/start_live_classroom.html",{"matieres":matieres,"session_years":session_years})

def start_live_classroom_process(request):
    session_year=request.POST.get("session_year")
    matiere=request.POST.get("matiere")

    matiere_obj=Matieres.objects.get(id=matiere)
    session_obj=SessionYearModel.objects.get(id=session_year)
    checks=OnlineClassRoom.objects.filter(matiere=matiere_obj,session_years=session_obj,is_active=True).exists()
    if checks:
        data=OnlineClassRoom.objects.get(matiere=matiere_obj,session_years=session_obj,is_active=True)
        room_pwd=data.room_pwd
        roomname=data.room_name
    else:
        room_pwd=datetime.now().strftime('%Y%m-%d%H-%M%S-') + str(uuid4())
        roomname=datetime.now().strftime('%Y%m-%d%H-%M%S-') + str(uuid4())
        professeur_obj=Professeurs.objects.get(admin=request.user.id)
        onlineClass=OnlineClassRoom(room_name=roomname,room_pwd=room_pwd,matiere=matiere_obj,session_years=session_obj,started_by=professeur_obj,is_active=True)
        onlineClass.save()

    return render(request,"professeur_template/live_class_room_start.html",{"username":request.user.username,"password":room_pwd,"roomid":roomname,"matiere":matiere_obj.matiere_name,"session_year":session_obj})


def returnHtmlWidget(request):
    return render(request,"widget.html")