import json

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

from student_management_app.forms import AddStudentForm, EditStudentForm, AddPeriodeForm, EditPeriodeForm, AddExamenBlancForm
from student_management_app.models import ArchiveAnnee, CustomUser, MoyenneCategorie, Professeurs, Classes, Matieres, PromotionHistorique, StatsClasseTrimestre, Students, SessionYearModel, \
    FeedBackStudent, FeedBackProfesseurs, LeaveReportStudent, LeaveReportProfesseur, Attendance, AttendanceReport, \
    NotificationStudent, NotificationProfesseurs, Periode, CategorieMatiere, Note, RangMatiere, Moyenne, MoyenneAnnuelle, \
        Bulletin, Comportement, ExamenBlanc, NumeroTableExamen, ExamenNote, MoyenneExamen, Economes, Secretaire, Surveillant
            
import random
import string
from pathlib import Path
from PIL import Image as PILImage, UnidentifiedImageError
from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
from io import BytesIO
from reportlab.pdfgen import canvas
from operator import attrgetter
from django.db.models.functions import DenseRank, RowNumber
import zipfile
from django.db.models import F, Window
import datetime
from reportlab.lib.utils import ImageReader
from django.db.models import F, Sum, ExpressionWrapper, Case, When
from django.template.loader import get_template

import matplotlib
matplotlib.use('agg')
import matplotlib.pyplot as plt


import qrcode
from django.core.files import File

import decimal


from django.contrib.staticfiles import finders

from openpyxl import Workbook
from django.http import HttpResponse


import decimal
from django.db.models import Exists, OuterRef


school_name = "LYCEE DE SOTUBOUA"

def admin_home(request):
    student_count1=Students.objects.all().count()
    professeur_count=Professeurs.objects.all().count()
    matiere_count=Matieres.objects.all().count()
    classe_count=Classes.objects.all().count()

    classe_all=Classes.objects.all()
    classe_name_list=[]
    matiere_count_list=[]
    student_count_list_in_classe=[]
    for classe in classe_all:
        matieres=Matieres.objects.filter(classe_id=classe.id).count()
        students=Students.objects.filter(classe_id=classe.id).count()
        classe_name_list.append(classe.classe_name)
        matiere_count_list.append(matieres)
        student_count_list_in_classe.append(students)

    matieres_all=Matieres.objects.all()
    matiere_list=[]
    student_count_list_in_matiere=[]
    for matiere in matieres_all:
        classe=Classes.objects.get(id=matiere.classe_id.id)
        student_count=Students.objects.filter(classe_id=classe.id).count()
        matiere_list.append(matiere.matiere_name)
        student_count_list_in_matiere.append(student_count)

    professeurs=Professeurs.objects.all()
    attendance_present_list_professeur=[]
    attendance_absent_list_professeur=[]
    professeur_name_list=[]
    for professeur in professeurs:
        matiere_ids=Matieres.objects.filter(professeur_id=professeur.admin.id)
        attendance=Attendance.objects.filter(matiere_id__in=matiere_ids).count()
        leaves=LeaveReportProfesseur.objects.filter(professeur_id=professeur.id,leave_status=1).count()
        attendance_present_list_professeur.append(attendance)
        attendance_absent_list_professeur.append(leaves)
        professeur_name_list.append(professeur.admin.username)

    students_all=Students.objects.all()
    attendance_present_list_student=[]
    attendance_absent_list_student=[]
    student_name_list=[]
    for student in students_all:
        attendance=AttendanceReport.objects.filter(student_id=student.id,status=True).count()
        absent=AttendanceReport.objects.filter(student_id=student.id,status=False).count()
        leaves=LeaveReportStudent.objects.filter(student_id=student.id,leave_status=1).count()
        attendance_present_list_student.append(attendance)
        attendance_absent_list_student.append(leaves+absent)
        student_name_list.append(student.admin.username)


    return render(request,"hod_template/home_content.html",{"student_count":student_count1,"professeur_count":professeur_count,"matiere_count":matiere_count,"classe_count":classe_count,"classe_name_list":classe_name_list,"matiere_count_list":matiere_count_list,"student_count_list_in_classe":student_count_list_in_classe,"student_count_list_in_matiere":student_count_list_in_matiere,"matiere_list":matiere_list,"professeur_name_list":professeur_name_list,"attendance_present_list_professeur":attendance_present_list_professeur,"attendance_absent_list_professeur":attendance_absent_list_professeur,"student_name_list":student_name_list,"attendance_present_list_student":attendance_present_list_student,"attendance_absent_list_student":attendance_absent_list_student})


def add_anneescolaire(request):
    return render(request,"hod_template/add_annneescolaire_template.html")

def add_anneescolaire_save(request):
    if request.method!="POST":
        return HttpResponseRedirect(reverse("add_anneescolaire"))
    else:
        anneescolaire=request.POST.get("anneescolaire")
        session_start_year=request.POST.get("session_start")
        session_end_year=request.POST.get("session_end")
        is_complete=request.POST.get("is_complete")
        
        if is_complete == 'on':
            is_complete = True
        else:
            is_complete = False

        try:
            sessionyear=SessionYearModel(nom=anneescolaire,session_start_year=session_start_year,session_end_year=session_end_year,is_complete=is_complete)
            sessionyear.save()
            messages.success(request, "Successfully Added Session")
            return HttpResponseRedirect(reverse("add_anneescolaire"))
        except Exception as e:
            messages.error(request, f"Failed to Add Session: {str(e)}")
            return HttpResponseRedirect(reverse("add_anneescolaire"))
        
# views.py
def delete_anneescolaire(request, annee_id):
    if request.method == 'POST':
        try:
            annee = SessionYearModel.objects.get(id=annee_id)
            nom_annee = annee.nom
            annee.delete()
            messages.success(request, f"L'année scolaire {nom_annee} a été supprimée avec succès.")
        except SessionYearModel.DoesNotExist:
            messages.error(request, "L'année scolaire n'existe pas.")
        except Exception as e:
            messages.error(request, f"Une erreur est survenue : {str(e)}")
    return redirect('manage_anneescolaire')
        

def add_periode(request):
    form=AddPeriodeForm()
    return render(request,"hod_template/add_periode_template.html",{"form":form})

def add_periode_save(request):
    if request.method!="POST":
        return HttpResponse("Method Not Allowed")
    else:
        form=AddPeriodeForm(request.POST)
        if form.is_valid():
            periode_name=form.cleaned_data["nom"]
            session_year_id=form.cleaned_data["annee_scolaire"]


            try:
                periode=Periode(periode_name=periode_name)
                session_year=SessionYearModel.objects.get(id=session_year_id)
                periode.annee_scolaire=session_year
                periode.save()
                messages.success(request,"Successfully Added Periode")
                return HttpResponseRedirect(reverse("add_periode"))
            except Exception as e:
                messages.error(request,f"Failed to Add Periode: {str(e)}")
                return HttpResponseRedirect(reverse("add_periode"))
        else:
            form=AddPeriodeForm(request.POST)
            return render(request, "hod_template/add_periode_template.html", {"form": form})
        
def delete_periode(request, periode_id):
    if request.method == 'POST':
        try:
            periode = Periode.objects.get(id=periode_id)
            
            # Vérifier si l'année scolaire est terminée
            if periode.annee_scolaire.is_complete:
                messages.error(request, "Impossible de supprimer une période d'une année scolaire terminée.")
                return redirect('manage_periode')
            
            nom_periode = periode.periode_name
            periode.delete()
            messages.success(request, f"La période '{nom_periode}' a été supprimée avec succès.")
            
        except Periode.DoesNotExist:
            messages.error(request, "La période n'existe pas.")
        except Exception as e:
            messages.error(request, f"Une erreur est survenue : {str(e)}")
    
    return redirect('manage_periode')



def add_examen_blanc(request):
    if request.method == 'POST':
        form = AddExamenBlancForm(request.POST)
        if form.is_valid():
            nom = form.cleaned_data['nom']
            annee_scolaire_id = form.cleaned_data['annee_scolaire']
            classes_ids = form.cleaned_data['classes_concernees']
            
            # Récupérer l'année scolaire sélectionnée
            annee_scolaire = SessionYearModel.objects.get(id=annee_scolaire_id)
            
            # Créer l'examen blanc
            examen_blanc = ExamenBlanc.objects.create(
                nom=nom,
                annee_scolaire=annee_scolaire
            )
            
            # Ajouter les classes concernées
            examen_blanc.classes_concernees.set(Classes.objects.filter(id__in=classes_ids))
            
            # Appeler la méthode pour assigner les numéros de table
            examen_blanc.assigner_numero_table()
            
            return redirect('admin_home')  # Rediriger après la création
    else:
        form = AddExamenBlancForm()

    return render(request, 'hod_template/add_examen_blanc_template.html', {'form': form})


def afficher_eleves_concernes1(request, examen_blanc_id):
    # Récupérer l'examen blanc
    examen_blanc = get_object_or_404(ExamenBlanc, id=examen_blanc_id)
    
    # Récupérer les élèves des classes concernées par cet examen
    eleves_concernes = Students.objects.filter(classe_id__in=examen_blanc.classes_concernees.all()).order_by('admin__first_name', 'admin__last_name')

    # Rendre les données dans le template
    return render(request, 'hod_template/afficher_eleves_concernes_examen.html', {
        'examen_blanc': examen_blanc,
        'eleves_concernes': eleves_concernes
    })
    


def afficher_eleves_concernes(request, examen_blanc_id):
    # Récupérer l'examen blanc
    examen_blanc = get_object_or_404(ExamenBlanc, id=examen_blanc_id)
    
    # Récupérer les élèves des classes concernées par cet examen
    eleves_concernes = Students.objects.filter(classe_id__in=examen_blanc.classes_concernees.all()).order_by('admin__first_name', 'admin__last_name')

    # Récupérer les numéros de table pour chaque élève
    numeros_table = {}
    for eleve in eleves_concernes:
        try:
            numero_table = NumeroTableExamen.objects.get(examen_blanc=examen_blanc, student=eleve)
            numeros_table[eleve.id] = numero_table.numero_table
        except NumeroTableExamen.DoesNotExist:
            numeros_table[eleve.id] = None
    
    numero_table_eleves = NumeroTableExamen.objects.filter(examen_blanc=examen_blanc)
    for numero_table_eleve in numero_table_eleves:
        print(numero_table_eleve.numero_table)
    # Rendre les données dans le template
    return render(request, 'hod_template/view_examen_students.html', {
        'examen_blanc': examen_blanc,
        'eleves_concernes': eleves_concernes,
        'numeros_table': numeros_table,
        'numero_table_eleves':numero_table_eleves,
    })


def list_eleve_examen_generate_pdf(request, examen_blanc_id):
    # Récupérer l'examen blanc
    examen_blanc = get_object_or_404(ExamenBlanc, id=examen_blanc_id)
    
    # Récupérer les élèves des classes concernées par cet examen
    eleves_concernes = Students.objects.filter(classe_id__in=examen_blanc.classes_concernees.all()).order_by('admin__first_name', 'admin__last_name')

    # Récupérer les numéros de table pour chaque élève
    numeros_table = {}
    for eleve in eleves_concernes:
        try:
            numero_table = NumeroTableExamen.objects.get(examen_blanc=examen_blanc, student=eleve)
            numeros_table[eleve.id] = numero_table.numero_table
        except NumeroTableExamen.DoesNotExist:
            numeros_table[eleve.id] = None
    
    numero_table_eleves = NumeroTableExamen.objects.filter(examen_blanc=examen_blanc)

    # Créer un objet BytesIO pour stocker le PDF
    buffer = BytesIO()

    # Créer un SimpleDocTemplate pour gérer le document PDF
    doc = SimpleDocTemplate(buffer, pagesize=letter)

    # Créer un tableau pour les données des élèves
    col_widths = [100, 150, 150, 50, 100]
    table_data = [['N° de Table', 'NOM', 'PRENOM', 'SEXE', 'Date de Nais']] + \
                 [[numero_table_eleve.numero_table, numero_table_eleve.student.admin.first_name, numero_table_eleve.student.admin.last_name, numero_table_eleve.student.gender, numero_table_eleve.student.date_naissance] for numero_table_eleve in numero_table_eleves]
    table = Table(table_data, colWidths=col_widths, rowHeights=None)

    # Appliquer un style au tableau
    style = TableStyle([('BACKGROUND', (0, 0), (-1, 0), colors.gray),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                        ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
                        ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                        ('GRID', (0, 0), (-1, -1), 1, colors.black)])

    table.setStyle(style)

    elements = []
    
    heading_style = getSampleStyleSheet()['Heading2']
    heading_style.alignment = 1  # 0=Left, 1=Center, 2=Right
    elements.append(Paragraph(school_name, heading_style))
    elements.append(Paragraph("Liste des élèves du " + examen_blanc.nom, getSampleStyleSheet()['Heading1']))
    elements.append(table)
    

    # Générer le PDF
    doc.build(elements)

    # Récupérer le contenu du buffer
    pdf = buffer.getvalue()
    buffer.close()

    # Retourner le PDF en tant que réponse HTTP pour le téléchargement ou l'affichage
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="Liste des eleves du {examen_blanc.nom}.pdf"'
    response.write(pdf)
    return response




def add_secretaire_save(request):
    if request.method!="POST":
        return HttpResponse("Method Not Allowed")
    else:
        first_name=request.POST.get("first_name")
        last_name=request.POST.get("last_name")
        username=request.POST.get("username")
        email=request.POST.get("email")
        password=request.POST.get("password")
        address=request.POST.get("address")
        try:
            user=CustomUser.objects.create_user(username=username,password=password,email=email,last_name=last_name,first_name=first_name,user_type="5")
            user.secretaires.address=address
            user.save()
            messages.success(request,"Successfully Added secretaire")
            return HttpResponseRedirect(reverse("add_secretaire"))
        except Exception as e:
            messages.error(request,f"Failed to Add secretaire: {str(e)}")
            print(e)
            return HttpResponseRedirect(reverse("add_secretaire"))


def add_secretaire(request):
    return render(request,"hod_template/add_secretaire_template.html")

def add_professeur(request):
    return render(request,"hod_template/add_professeur_template.html")

def add_professeur_save(request):
    if request.method!="POST":
        return HttpResponse("Method Not Allowed")
    else:
        first_name=request.POST.get("first_name")
        last_name=request.POST.get("last_name")
        username=request.POST.get("username")
        email=request.POST.get("email")
        password=request.POST.get("password")
        address=request.POST.get("address")
        try:
            user=CustomUser.objects.create_user(username=username,password=password,email=email,last_name=last_name,first_name=first_name,user_type="2")
            user.professeurs.address=address
            user.save()
            messages.success(request,"Successfully Added Professeur")
            return HttpResponseRedirect(reverse("add_professeur"))
        except Exception as e:
            messages.error(request,f"Failed to Add Professeur: {str(e)}")
            return HttpResponseRedirect(reverse("add_professeur"))



def add_econome(request):
    return render(request,"hod_template/add_econome_template.html")

def add_econome_save(request):
    if request.method!="POST":
        return HttpResponse("Method Not Allowed")
    else:
        first_name=request.POST.get("first_name")
        last_name=request.POST.get("last_name")
        username=request.POST.get("username")
        email=request.POST.get("email")
        password=request.POST.get("password")
        address=request.POST.get("address")
        try:
            user=CustomUser.objects.create_user(username=username,password=password,email=email,last_name=last_name,first_name=first_name,user_type=4)
            user.economes.address=address
            user.save()
            messages.success(request,"Successfully Added econome")
            return HttpResponseRedirect(reverse("add_econome"))
        except Exception as e:
            messages.error(request,f"Failed to Add econome: {str(e)}")
            return HttpResponseRedirect(reverse("add_econome"))
       
def add_classe(request):
    professeurs=Professeurs.objects.all()
    return render(request,"hod_template/add_classe_template.html",{"professeurs":professeurs})

def add_classe_save(request):
    if request.method!="POST":
        return HttpResponse("Method Not Allowed")
    else:
        classe=request.POST.get("classe")
        professeur_id=request.POST.get("professeur")
        professeur=Professeurs.objects.get(id=professeur_id)
        try:
            classe_model=Classes(classe_name=classe, titulaire=professeur)
            classe_model.save()
            messages.success(request,"Successfully Added Classe")
            return HttpResponseRedirect(reverse("add_classe"))
        except Exception as e:
            print(e)
            messages.error(request,f"Failed To Add Classe : {str(e)}")
            return HttpResponseRedirect(reverse("add_classe"))
        
def add_categorie_matiere(request):
    return render(request,"hod_template/add_categorie_matiere_template.html")

def add_categorie_matiere_save(request):
    if request.method!="POST":
        return HttpResponse("Method Not Allowed")
    else:
        categorie_matiere=request.POST.get("categorie_matiere")
        try:
            categorie_matiere_model=CategorieMatiere(nom=categorie_matiere)
            categorie_matiere_model.save()
            messages.success(request,"Catégorie de la matière est ajouté avec succès")
            return HttpResponseRedirect(reverse("add_categorie_matiere"))
        except Exception as e:
            print(e)
            messages.error(request,f"Echec d'ajout de la catégorie : {str(e)}")
            return HttpResponseRedirect(reverse("add_categorie_matiere"))


import unicodedata

def generate_default_password(length=10):
    """Génère un mot de passe par défaut sécurisé"""
    # Inclure majuscules, minuscules, chiffres
    uppercase = string.ascii_uppercase
    lowercase = string.ascii_lowercase
    digits = string.digits
    
    # Assurer au moins un caractère de chaque type
    password = [
        random.choice(uppercase),
        random.choice(lowercase), 
        random.choice(digits)
    ]
    
    # Compléter avec des caractères aléatoires
    all_characters = uppercase + lowercase + digits
    password += [random.choice(all_characters) for _ in range(length - 3)]
    
    # Mélanger le mot de passe
    random.shuffle(password)
    return ''.join(password)

def remove_accents(input_str):
    """Supprime les accents d'une chaîne de caractères"""
    nfkd_form = unicodedata.normalize('NFKD', input_str)
    return "".join([c for c in nfkd_form if not unicodedata.combining(c)])

def generate_student_email(first_name, last_name, numero_matricule):
    """Génère un email automatique pour l'étudiant"""
    # Nettoyer les noms pour enlever les accents et caractères spéciaux
    first_name_clean = remove_accents(first_name.lower().replace(' ', ''))
    last_name_clean = remove_accents(last_name.lower().replace(' ', ''))
    matricule_clean = numero_matricule.lower().replace(' ', '')
    
    # Créer l'email : prenom.nom@matricule.ecole.com
    email = f"{first_name_clean}.{last_name_clean}@{matricule_clean}.ecole.com"
    
    # Vérifier si l'email existe déjà et ajouter un numéro si nécessaire
    counter = 1
    original_email = email
    while CustomUser.objects.filter(email=email).exists():
        base_email = original_email.split('@')[0]
        email = f"{base_email}{counter}@{original_email.split('@')[1]}"
        counter += 1
    
    return email

def add_student_save(request):
    if request.method != "POST":
        return HttpResponse("Method Not Allowed")
    else:
        form = AddStudentForm(request.POST, request.FILES)
        if form.is_valid():
            first_name = form.cleaned_data["first_name"]
            last_name = form.cleaned_data["last_name"]
            address = form.cleaned_data["address"]
            numero_matricule = form.cleaned_data["numero_matricule"]
            statut = form.cleaned_data["statut"]
            contact_parent = form.cleaned_data["contact_parent"]
            annee_scolaire_id = form.cleaned_data["annee_scolaire"]
            date_naissance = form.cleaned_data["date_naissance"]
            aptitude_sport = form.cleaned_data["aptitude_sport"]
            classe_obj = form.cleaned_data["classe"]
            annee_scolaire_obj = form.cleaned_data["annee_scolaire"]

            sex = form.cleaned_data["sex"]

            # Génération automatique de l'email et du mot de passe
            email = generate_student_email(first_name, last_name, numero_matricule)
            password = generate_default_password()

            # Photo de profil facultative
            if 'profile_pic' in request.FILES:
                profile_pic = request.FILES['profile_pic']
                fs = FileSystemStorage()
                filename = fs.save(profile_pic.name, profile_pic)
                profile_pic_url = fs.url(filename)
            else:
                profile_pic_url = ""

            try:
                user = CustomUser.objects.create_user(
                    username=email,
                    password=password,
                    email=email,
                    last_name=last_name,
                    first_name=first_name,
                    user_type="3"
                )
                
                # Récupérer les objets liés
                # classe_obj = Classes.objects.get(id=classe_id)
                # annee_scolaire_obj = SessionYearModel.objects.get(id=annee_scolaire_id)
                
                # Mettre à jour le profil étudiant
                user.students.address = address
                user.students.classe_id = classe_obj
                user.students.annee_scolaire = annee_scolaire_obj
                user.students.gender = sex
                user.students.numero_matricule = numero_matricule
                user.students.statut = statut
                user.students.contact_parent = contact_parent
                user.students.date_naissance = date_naissance
                user.students.aptitude_sport = aptitude_sport
                user.students.profile_pic = profile_pic_url
                user.students.save()
                
                # Préparer les données pour l'affichage
                generated_credentials = {
                    'email': email,
                    'password': password
                }
                
                # Message de succès
                success_message = f"Student account created successfully! Email: {email}"
                messages.success(request, success_message)
                
                # Réinitialiser le formulaire et passer les identifiants
                form = AddStudentForm()
                return render(request, "hod_template/add_student_template.html", {
                    "form": form,
                    "generated_credentials": generated_credentials
                })
                
            except Exception as e:
                error_message = f"Failed to Add Student: {str(e)}"
                print(error_message)
                messages.error(request, error_message)
                return render(request, "hod_template/add_student_template.html", {"form": form})
        else:
            return render(request, "hod_template/add_student_template.html", {"form": form})


def add_student(request):
    form = AddStudentForm()
    return render(request, "hod_template/add_student_template.html", {"form": form})


def add_matiere(request):
    classes=Classes.objects.all()
    professeurs=CustomUser.objects.filter(user_type=2)
    return render(request,"hod_template/add_matiere_template.html",{"professeurs":professeurs,"classes":classes})

def add_matiere_classe(request, classe_id):
    classe=Classes.objects.get(id=classe_id)
    professeurs=Professeurs.objects.all()
    categories=CategorieMatiere.objects.all()
    return render(request,"hod_template/add_matiere_classe_template.html",{"professeurs":professeurs,"classe":classe,"categories":categories})

def add_matiere_save(request):
    if request.method!="POST":
        return HttpResponse("<h2>Method Not Allowed</h2>")
    else:
        matiere_name=request.POST.get("matiere_name")
        classe_id=request.POST.get("classe")
        coefficient=request.POST.get("coefficient")
        categorie_id=request.POST.get("categorie")
        categorie=CategorieMatiere.objects.get(id=categorie_id)
        classe=Classes.objects.get(id=classe_id)
        professeur_id=request.POST.get("professeur")
        professeur=Professeurs.objects.get(id=professeur_id)

        try:
            matiere=Matieres(matiere_name=matiere_name,classe_id=classe,professeur_id=professeur,categorie=categorie,coefficient=coefficient)
            matiere.save()
            messages.success(request,"Successfully Added Matiere")
            return HttpResponseRedirect(reverse("voirClasses"))
        except Exception as e:
            messages.error(request,f"Failed to Add Matiere: {str(e)}")
            return HttpResponseRedirect(reverse("voirClasses"))


def export_professeurs_excel(request):
    professeurs = Professeurs.objects.all().order_by("admin__first_name")

    wb = Workbook()
    ws = wb.active
    ws.title = "Liste des Professeurs"

    # En-têtes
    headers = [
        "N°",
        "Nom",
        "Prénom",
        "Email",
        "Adresse",
        "Nombre d'élèves enseignés",
        "Dernière connexion",
        "Date d'inscription",
    ]
    ws.append(headers)

    # Données
    for i, prof in enumerate(professeurs, start=1):
        ws.append([
            i,
            prof.admin.first_name,
            prof.admin.last_name,
            prof.admin.email,
            prof.address,
            prof.nombre_eleves_enseignes(),
            prof.admin.last_login.strftime("%d-%m-%Y %H:%M") if prof.admin.last_login else "",
            prof.admin.date_joined.strftime("%d-%m-%Y"),
        ])

    # Réponse HTTP
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = "attachment; filename=liste_professeurs.xlsx"

    wb.save(response)
    return response



def manage_professeur(request):
    context = {"professeurs": Professeurs.objects.all().order_by("admin__first_name"),
               }
    return render(request,"hod_template/manage_professeur_template.html",context)

def manage_secretaire(request):
    context = {"secretaires": Secretaire.objects.all().order_by("admin__first_name"),
               }
    return render(request,"hod_template/manage_secretaire_template.html",context)

def manage_econome(request):
    context = {"economes": Economes.objects.all().order_by("admin__first_name"),
               }
    return render(request,"hod_template/manage_econome_template.html",context)

def manage_student(request):
    annee_scolaire_id = request.GET.get('annee_scolaire', None)
    
    if annee_scolaire_id:
        annee_scolaire = get_object_or_404(SessionYearModel, pk=annee_scolaire_id)
    else:
        annee_scolaire = SessionYearModel.objects.filter(is_complete=False).first()

    students = Students.objects.filter(annee_scolaire=annee_scolaire).order_by('admin__first_name')
    annees_scolaires = SessionYearModel.objects.all()
    classes_info = Classes.objects.annotate(nombre_eleves=Count('students')).select_related('titulaire__admin').order_by('classe_name')

    return render(request,"hod_template/manage_student_template.html",{
        "students":students,
        "classes_info":classes_info,
        
        'annees_scolaires': annees_scolaires,
        'annee_scolaire_selected': annee_scolaire,
        })


def manage_matiere1(request):
    matieres=Matieres.objects.all()
    return render(request,"hod_template/manage_matiere_template.html",{"matieres":matieres})

def manage_matiere_classe(request, classe_id):
    classe = get_object_or_404(Classes, pk=classe_id)
    matieres = Matieres.objects.filter(classe_id=classe).order_by('coefficient')
    return render(request,"hod_template/manage_matiere_classe_template.html",{"matieres":matieres,"classe":classe})

def manage_matiere(request):
    matieres=Matieres.objects.all()
    classes = Classes.objects.all()
    return render(request,"hod_template/manage_matiere_template.html",{"matieres":matieres,"classes":classes})

def manage_anneescolaire(request):
    anneescolaires=SessionYearModel.objects.all()
    return render(request,"hod_template/manage_anneescolaire_template.html",{"anneescolaires":anneescolaires})

def manage_periode(request):
    periodes=Periode.objects.all()
    return render(request,"hod_template/manage_periode_template.html",{"periodes":periodes})

def manage_examen(request):
    examens=ExamenBlanc.objects.all()
    return render(request,"hod_template/examens_template.html",{"examens":examens})

def edit_examen(request):
    if request.method == "POST":
        try:
            # Récupérer l'ID de l'examen à modifier
            examen_id = request.POST.get('examen_id')
            if not examen_id:
                messages.error(request, "ID de l'examen manquant.")
                return redirect('liste_examens')
            
            # Récupérer l'examen existant
            examen = get_object_or_404(ExamenBlamen, id=examen_id)
            
            # Récupérer les nouvelles données du formulaire
            nom = request.POST.get('nom')
            annee_scolaire_id = request.POST.get('annee_scolaire')
            classes_ids = request.POST.getlist('classes')  # getlist pour les checkboxes multiples
            
            # Validation des données
            if not nom or not annee_scolaire_id or not classes_ids:
                messages.error(request, "Tous les champs sont obligatoires.")
                return redirect('liste_examens')
            
            # Vérifier si l'année scolaire existe
            annee_scolaire = get_object_or_404(SessionYearModel, id=annee_scolaire_id)
            
            # Vérifier si les classes existent
            classes_concernées = []
            for classe_id in classes_ids:
                classe = get_object_or_404(Classes, id=classe_id)
                classes_concernées.append(classe)
            
            # Mettre à jour l'examen
            examen.nom = nom.strip()
            examen.annee_scolaire = annee_scolaire
            
            # Sauvegarder d'abord l'examen pour avoir un ID
            examen.save()
            
            # Mettre à jour les classes concernées (ManyToMany)
            # D'abord, on efface les anciennes relations
            examen.classes_concernees.clear()
            
            # Ensuite, on ajoute les nouvelles classes
            for classe in classes_concernées:
                examen.classes_concernees.add(classe)
            
            # Sauvegarder à nouveau pour persister les relations ManyToMany
            examen.save()
            
            messages.success(request, f"L'examen '{examen.nom}' a été modifié avec succès.")
            
            # Si la requête est AJAX, retourner une réponse JSON
            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'message': f"L'examen '{examen.nom}' a été modifié avec succès.",
                    'examen_id': examen.id,
                    'examen_nom': examen.nom
                })
            
        except Exception as e:
            error_message = f"Une erreur s'est produite lors de la modification : {str(e)}"
            messages.error(request, error_message)
            
            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': error_message
                }, status=400)
    
    # Redirection par défaut
    return redirect('manage_examen')


# Fonction pour l'assignation des numéros de table
def assigner_numero_table(request):
    if request.method == "POST":
        try:
            examen_id = request.POST.get('examen_id')
            examen = get_object_or_404(ExamenBlanc, id=examen_id)
            
            # Vérifier si des numéros ont déjà été attribués
            from .models import NumeroTableExamen
            if NumeroTableExamen.objects.filter(examen_blanc=examen).exists():
                messages.warning(request, f"Les numéros de table ont déjà été attribués pour l'examen '{examen.nom}'. Ils seront réinitialisés.")
                # Supprimer les anciens numéros
                NumeroTableExamen.objects.filter(examen_blanc=examen).delete()
            
            # Appeler la méthode du modèle
            examen.assigner_numero_table()
            
            # Récupérer le nombre d'élèves affectés
            num_tables = NumeroTableExamen.objects.filter(examen_blanc=examen).count()
            
            messages.success(request, f"Les numéros de table ont été assignés avec succès à {num_tables} élèves pour l'examen '{examen.nom}'.")
            
            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'message': f"Les numéros de table ont été assignés avec succès à {num_tables} élèves.",
                    'num_tables': num_tables
                })
                
        except Exception as e:
            error_message = f"Erreur lors de l'assignation des numéros : {str(e)}"
            messages.error(request, error_message)
            
            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': error_message
                }, status=400)
    
    return redirect('manage_examen')

def delete_examen(request, examen_id):
    examen = get_object_or_404(ExamenBlanc, id=examen_id)

    if request.method == "POST":
        examen.delete()
        messages.success(request, "Examen supprimé avec succès.")
        return redirect('manage_examen')

    messages.error(request, "Action non autorisée.")
    return redirect('manage_examen')


def choose_examen_to_add_note(request):
    annee_scolaire_id = request.GET.get('annee_scolaire', None)
    
    if annee_scolaire_id:
        annee_scolaire = get_object_or_404(SessionYearModel, pk=annee_scolaire_id)
    else:
        annee_scolaire = SessionYearModel.objects.filter(is_complete=False).first()

    annees_scolaires = SessionYearModel.objects.all()
    examens=ExamenBlanc.objects.filter(annee_scolaire=annee_scolaire)
    return render(request,"hod_template/choose_Examen_To_Add_Notes.html",{
        "examens":examens,
        'annees_scolaires': annees_scolaires,
        'annee_scolaire_selected': annee_scolaire,
        })
    
def choose_examen_to_view_note(request):
    annee_scolaire_id = request.GET.get('annee_scolaire', None)
    
    if annee_scolaire_id:
        annee_scolaire = get_object_or_404(SessionYearModel, pk=annee_scolaire_id)
    else:
        annee_scolaire = SessionYearModel.objects.filter(is_complete=False).first()

    annees_scolaires = SessionYearModel.objects.all()
    examens=ExamenBlanc.objects.filter(annee_scolaire=annee_scolaire)
    return render(request,"hod_template/choose_Examen_To_View_Notes.html",{
        "examens":examens,
        'annees_scolaires': annees_scolaires,
        'annee_scolaire_selected': annee_scolaire,
        })
    
def choose_examen_to_view_results(request):
    annee_scolaire_id = request.GET.get('annee_scolaire', None)
    
    if annee_scolaire_id:
        annee_scolaire = get_object_or_404(SessionYearModel, pk=annee_scolaire_id)
    else:
        annee_scolaire = SessionYearModel.objects.filter(is_complete=False).first()

    annees_scolaires = SessionYearModel.objects.all()
    examens=ExamenBlanc.objects.filter(annee_scolaire=annee_scolaire)
    return render(request,"hod_template/choose_Examen_To_View_Results.html",{
        "examens":examens,
        'annees_scolaires': annees_scolaires,
        'annee_scolaire_selected': annee_scolaire,
        })

def manage_categorie(request):
    categories=CategorieMatiere.objects.all()
    return render(request,"hod_template/manage_categorie_template.html",{"categories":categories})

def manage_classe(request):
    # Annotate the number of students and order by classe_name alphabetically
    classes_info = Classes.objects.annotate(nombre_eleves=Count('students')).select_related('titulaire__admin').order_by('classe_name')

    context = {
        'classes_info': classes_info,
    }
    return render(request, "hod_template/manage_classe_template.html", context)

def showClasse(request, classe_id):


    classe = get_object_or_404(Classes, pk=classe_id)

    # Récupérer l'année scolaire sélectionnée, sinon l'année en cours
    annee_scolaire_id = request.GET.get('annee_scolaire', None)
    
    
    
    if annee_scolaire_id:
        annee_scolaire = get_object_or_404(SessionYearModel, pk=annee_scolaire_id)
    else:
        annee_scolaire = SessionYearModel.objects.filter(is_complete=False).first()

    eleves = Students.objects.filter(classe_id=classe, annee_scolaire=annee_scolaire).order_by('admin__first_name')
    annees_scolaires = SessionYearModel.objects.all()
    trimestres = Periode.objects.filter(annee_scolaire=annee_scolaire)
    comportement = Comportement.objects.all()
    periode = Periode.objects.filter(annee_scolaire=SessionYearModel.get_current_session()).first()
    
    eleves_aspects = {}
    eleves_aspects_points = {}
    for eleve in eleves:
        aspects = eleve.comportements.all()
        eleves_aspects[eleve.admin.first_name] = [aspect.aspect for aspect in aspects]
        eleves_aspects_points[eleve.admin.first_name] = [aspect.points for aspect in aspects]
        
    for eleve, aspect in eleves_aspects.items():
        print(f'{eleve} : {aspect}')
    for eleve, aspect in eleves_aspects_points.items():
        print(f'{eleve} : {aspect}')
        
    
        
    return render(request, "hod_template/show-classe.html", {
        'classe': classe,
        'eleves': eleves,
        'annees_scolaires': annees_scolaires,
        'annee_scolaire_selected': annee_scolaire,
        'trimestres':trimestres,
    })


def export_eleves_classe_excel(request, classe_id):
    classe = get_object_or_404(Classes, pk=classe_id)

    # Année scolaire
    annee_scolaire_id = request.GET.get('annee_scolaire')
    if annee_scolaire_id:
        annee_scolaire = get_object_or_404(SessionYearModel, pk=annee_scolaire_id)
    else:
        annee_scolaire = SessionYearModel.objects.filter(is_complete=False).first()

    eleves = Students.objects.filter(
        classe_id=classe,
        annee_scolaire=annee_scolaire
    ).order_by('admin__first_name')

    # Création du fichier Excel
    wb = Workbook()
    ws = wb.active
    ws.title = f"Classe {classe.classe_name}"

    # En-têtes
    headers = [
        "N°", "Nom", "Prénom", "Matricule",
        "Date de naissance", "Sexe",
        "Statut", "Aptitude Sport", "Contact Parent"
    ]
    ws.append(headers)

    # Données
    for i, eleve in enumerate(eleves, start=1):
        ws.append([
            i,
            eleve.admin.first_name,
            eleve.admin.last_name,
            eleve.numero_matricule,
            eleve.date_naissance.strftime("%d-%m-%Y") if eleve.date_naissance else "",
            eleve.gender,
            eleve.statut,
            eleve.aptitude_sport,
            eleve.contact_parent
        ])

    # Réponse HTTP
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = (
        f'attachment; filename=Liste_eleves_{classe.classe_name}.xlsx'
    )

    wb.save(response)
    return response



def voirClasses(request):
    classes = Classes.objects.all()
    return render(request,"hod_template/voir-classes.html",{"classes":classes})
def choose_Classe_To_Add_Notes(request):
    classes = Classes.objects.all()
    return render(request,"hod_template/choose_Classe_To_Add_Notes.html",{"classes":classes})
def choose_Classe_To_View_Notes(request):
    classes = Classes.objects.all()
    return render(request,"hod_template/choose_Classe_To_View_Notes.html",{"classes":classes})
def choose_Classe_To_View_Results(request):
    classes = Classes.objects.all()
    return render(request,"hod_template/choose_Classe_To_View_Results.html",{"classes":classes})

def delete_student(request, student_id):
    student = get_object_or_404(Students, pk=student_id)
    user = student.admin
    user.delete()
    messages.success(request, "L'élève a été supprimé avec succès.")
    return redirect('manage_classe')  # Redirige vers la vue qui liste les classes ou les élèves
def delete_professeur(request, professeur_id):
    professeur = get_object_or_404(Professeurs, pk=professeur_id)
    user = professeur.admin
    user.delete()
    messages.success(request, "Le professeur a été supprimé avec succès.")
    return redirect('manage_professeur')  # Redirige vers la vue qui liste les classes ou les élèves
def delete_secretaire(request, secretaire_id):
    secretaire = get_object_or_404(Secretaire, pk=secretaire_id)
    user = secretaire.admin
    user.delete()  # 🔥 supprime le compte + le secrétaire
    
    messages.success(request, "Le secrétaire a été supprimé avec succès.")
    return redirect('manage_secretaire')  # Redirige vers la vue qui liste les classes ou les élèves
def delete_econome(request, econome_id):
    econome = get_object_or_404(Economes, pk=econome_id)
    user = econome.admin
    user.delete()
    messages.success(request, "L'econome a été supprimé avec succès.")
    return redirect('manage_econeme')  # Redirige vers la vue qui liste les classes ou les élèves
def delete_classe(request, classe_id):
    classe = get_object_or_404(Classes, pk=classe_id)
    classe.delete()
    messages.success(request, "La classe a été supprimé avec succès.")
    return redirect('manage_classe')  # Redirige vers la vue qui liste les classes ou les élèves
def delete_matiere(request, matiere_id):
    matiere = get_object_or_404(Matieres, pk=matiere_id)
    matiere.delete()
    messages.success(request, "La matière a été supprimé avec succès.")
    return redirect('manage_matiere')  # Redirige vers la vue qui liste les classes ou les élèves
def delete_categorie(request, categorie_id):
    categorie = get_object_or_404(CategorieMatiere, pk=categorie_id)
    categorie.delete()
    messages.success(request, "La categorie matière a été supprimé avec succès.")
    return redirect('manage_categorie')  # Redirige vers la vue qui liste les classes ou les élèves
def delete_note(request, note_id):
    note = get_object_or_404(Note, pk=note_id)
    classe_id = note.eleve.classe_id.id 
    note.delete()
    messages.success(request, "La note a été supprimée avec succès.")
    return redirect('view_note', classe_id=classe_id)  # Remplacez par la vue appropriée


def edit_professeur(request, professeur_id):
    print(f"Received professeur_id: {professeur_id}")  # Debug
    try:
        professeur = Professeurs.objects.get(id=professeur_id)
        print(f"Found professeur: {professeur.id}")  # Debug
        return render(request, "hod_template/edit_professeur_template.html", {"professeur": professeur, "id": professeur.id})
    except Professeurs.DoesNotExist:
        print("Professeur not found!")  # Debug
        messages.error(request, "Le professeur spécifié n'existe pas.")
        return HttpResponseRedirect(reverse("manage_professeur"))

def edit_professeur_save(request):
    if request.method != "POST":
        return HttpResponse("<h2>Method Not Allowed</h2>")
    else:
        professeur_id = request.POST.get("professeur_id")
        first_name = request.POST.get("first_name")
        last_name = request.POST.get("last_name")
        email = request.POST.get("email")
        username = request.POST.get("username")
        address = request.POST.get("address")
        try:
            # Récupérer l'objet Professeur par ID
            professeur_model = Professeurs.objects.get(admin=professeur_id)
            # Récupérer l'utilisateur associé
            user = professeur_model.admin
            
            # Mettre à jour les informations de l'utilisateur
            user.first_name = first_name
            user.last_name = last_name
            user.email = email
            user.username = username
            user.save()

            # Mettre à jour les informations du professeur
            professeur_model.address = address
            professeur_model.save()

            messages.success(request, "Successfully Edited Professeur")
            return HttpResponseRedirect(reverse("edit_professeur", kwargs={"professeur_id": professeur_id}))
        except Professeurs.DoesNotExist:
            messages.error(request, "Failed to Edit Professeur - Professeur not found")
            return HttpResponseRedirect(reverse("edit_professeur", kwargs={"professeur_id": professeur_id}))
        except CustomUser.DoesNotExist:
            messages.error(request, "Failed to Edit Professeur - User not found")
            return HttpResponseRedirect(reverse("edit_professeur", kwargs={"professeur_id": professeur_id}))
        except Exception as e:
            messages.error(request, f"Failed to Edit Professeur: {str(e)}")
            return HttpResponseRedirect(reverse("edit_professeur", kwargs={"professeur_id": professeur_id}))


def edit_secretaire(request, secretaire_id):
    print(f"Received secretaire_id: {secretaire_id}")  # Debug
    try:
        secretaire = Secretaire.objects.get(id=secretaire_id)
        print(f"Found secretaire: {secretaire.id}")  # Debug
        return render(request, "hod_template/edit_secretaire_template.html", {"secretaire": secretaire, "id": secretaire.id})
    except Secretaire.DoesNotExist:
        print("Secretaire not found!")  # Debug
        messages.error(request, "Le(La) secretaire spécifié n'existe pas.")
        return HttpResponseRedirect(reverse("manage_secretaire"))

def edit_secretaire_save(request):
    if request.method != "POST":
        return HttpResponse("<h2>Method Not Allowed</h2>")

    secretaire_id = request.POST.get("secretaire_id")
    first_name = request.POST.get("first_name")
    last_name = request.POST.get("last_name")
    email = request.POST.get("email")
    username = request.POST.get("username")
    address = request.POST.get("address")

    try:
        # 1️⃣ Récupérer le secretaire
        secretaire_model = Secretaire.objects.get(id=secretaire_id)

        # 2️⃣ Récupérer l'utilisateur associé
        user = secretaire_model.admin

        # 3️⃣ Mettre à jour l'utilisateur
        user.first_name = first_name
        user.last_name = last_name
        user.email = email
        user.username = username
        user.save()

        # 4️⃣ Mettre à jour le secretaire
        secretaire_model.address = address
        secretaire_model.save()

        messages.success(request, "Successfully Edited secretaire")
        return HttpResponseRedirect(
            reverse("edit_secretaire", kwargs={"secretaire_id": secretaire_id})
        )

    except Secretaire.DoesNotExist:
        messages.error(request, "Le(La) secretaire spécifié n'existe pas.")
        return HttpResponseRedirect(reverse("manage_secretaire"))

    except Exception as e:
        messages.error(request, f"Failed to Edit secretaire: {str(e)}")
        return HttpResponseRedirect(reverse("manage_secretaire"))



def edit_student(request,student_id):
    request.session['student_id']=student_id
    student=Students.objects.get(id=student_id)
    form=EditStudentForm()
    form.fields['email'].initial=student.admin.email
    form.fields['first_name'].initial=student.admin.first_name
    form.fields['last_name'].initial=student.admin.last_name
    form.fields['username'].initial=student.admin.username
    form.fields['address'].initial=student.address
    form.fields['numero_matricule'].initial=student.numero_matricule
    form.fields['statut'].initial=student.statut
    form.fields['contact_parent'].initial=student.contact_parent
    form.fields['date_naissance'].initial=student.date_naissance
    form.fields['aptitude_sport'].initial=student.aptitude_sport
    form.fields['classe'].initial=student.classe_id.id
    form.fields['sex'].initial=student.gender
    form.fields['annee_scolaire'].initial=student.annee_scolaire.id
    return render(request,"hod_template/edit_student_template.html",{"form":form,"id":student_id,"username":student.admin.username})

def edit_student_save(request):
    if request.method!="POST":
        return HttpResponse("<h2>Method Not Allowed</h2>")
    else:
        student_id=request.session.get("student_id")
        if student_id==None:
            return HttpResponseRedirect(reverse("manage_student"))
        print(f'Student Id :{student_id}')
        form=EditStudentForm(request.POST,request.FILES)
        if form.is_valid():
            first_name = form.cleaned_data["first_name"]
            last_name = form.cleaned_data["last_name"]
            username = form.cleaned_data["username"]
            email = form.cleaned_data["email"]
            address = form.cleaned_data["address"]
            numero_matricule = form.cleaned_data["numero_matricule"]
            statut = form.cleaned_data["statut"]
            contact_parent = form.cleaned_data["contact_parent"]
            date_naissance = form.cleaned_data["date_naissance"]
            aptitude_sport = form.cleaned_data["aptitude_sport"]
            annee_scolaire=form.cleaned_data["annee_scolaire"]
            classe_id = form.cleaned_data["classe"]
            sex = form.cleaned_data["sex"]

            if request.FILES.get('profile_pic',False):
                profile_pic=request.FILES['profile_pic']
                fs=FileSystemStorage()
                filename=fs.save(profile_pic.name,profile_pic)
                profile_pic_url=fs.url(filename)
            else:
                profile_pic_url=None


            try:
                # Récupérer l'objet Student via son ID
                student = Students.objects.get(id=student_id)
                
                # Récupérer l'utilisateur associé via le champ 'admin'
                user = student.admin

                # Vérifiez si le nom d'utilisateur a changé
                if user.username != username:
                    # Vérifiez que le nouveau nom d'utilisateur n'est pas déjà pris
                    if CustomUser.objects.filter(username=username).exclude(id=user.id).exists():
                        raise Exception("Le nom d'utilisateur existe déjà.")
                    user.username = username  # Mettre à jour le nom d'utilisateur uniquement s'il est différent
                
                # Mettre à jour les autres champs de l'utilisateur
                user.first_name = first_name
                user.last_name = last_name
                user.email = email
                user.save()


                student=Students.objects.get(id=student_id)
                student.address=address
                student.numero_matricule=numero_matricule
                student.statut=statut
                student.contact_parent=contact_parent
                student.date_naissance=date_naissance
                student.aptitude_sport=aptitude_sport
                session_year = SessionYearModel.objects.get(id=annee_scolaire)
                student.annee_scolaire = session_year
                student.gender=sex
                classe=Classes.objects.get(id=classe_id)
                student.classe_id=classe
                if profile_pic_url!=None:
                    student.profile_pic=profile_pic_url
                student.save()
                del request.session['student_id']
                messages.success(request,"Successfully Edited Student")
                return HttpResponseRedirect(reverse("edit_student",kwargs={"student_id":student_id}))
            except Exception as e:
                print(e)
                messages.error(request,f"Failed to Edit Student : {str(e)}")
                return HttpResponseRedirect(reverse("edit_student",kwargs={"student_id":student_id}))
        else:
            form=EditStudentForm(request.POST)
            student=Students.objects.get(admin=student_id)
            return render(request,"hod_template/edit_student_template.html",{"form":form,"id":student_id,"username":student.admin.username})

def edit_matiere(request,matiere_id):
    matiere=Matieres.objects.get(id=matiere_id)
    classes=Classes.objects.all()
    categories=CategorieMatiere.objects.all()
    professeurs=Professeurs.objects.all()
    return render(request,"hod_template/edit_matiere_template.html",{"matiere":matiere,"professeurs":professeurs,"classes":classes,"id":matiere_id,"categories":categories})

def edit_matiere_save(request):
    if request.method!="POST":
        return HttpResponse("<h2>Method Not Allowed</h2>")
    else:
        matiere_id=request.POST.get("matiere_id")
        matiere_name=request.POST.get("matiere_name")
        coefficient=request.POST.get("coefficient")
        categorie_matiere=request.POST.get("categorie")
        professeur_id=request.POST.get("professeur")
        classe_id=request.POST.get("classe")

        try:
            matiere=Matieres.objects.get(id=matiere_id)
            matiere.matiere_name=matiere_name
            matiere.coefficient=coefficient
            categorie_matiere=CategorieMatiere.objects.get(id=categorie_matiere)
            matiere.categorie=categorie_matiere
            professeur=Professeurs.objects.get(id=professeur_id)
            matiere.professeur_id=professeur
            classe=Classes.objects.get(id=classe_id)
            matiere.classe_id=classe
            matiere.save()

            messages.success(request,"Successfully Edited Matiere")
            return HttpResponseRedirect(reverse("edit_matiere",kwargs={"matiere_id":matiere_id}))
        except Exception as e:
            print(e)
            messages.error(request,"Failed to Edit Matiere")
            return HttpResponseRedirect(reverse("edit_matiere",kwargs={"matiere_id":matiere_id}))


def edit_anneescolaire(request,anneescolaire_id):
    anneescolaire=SessionYearModel.objects.get(id=anneescolaire_id)
    return render(request,"hod_template/edit_anneescolaire_template.html",{"anneescolaire":anneescolaire,"id":anneescolaire_id})

def edit_anneescolaire_save(request):
    if request.method!="POST":
        return HttpResponse("<h2>Method Not Allowed</h2>")
    else:
        anneescolaire_id=request.POST.get("anneescolaire_id")
        anneescolaire_name=request.POST.get("annneescolaire_name")
        session_start_year=request.POST.get("session_start")
        session_end_year=request.POST.get("session_end")
        is_complete=request.POST.get("is_complete")
        
        if is_complete == 'on':
            is_complete = True
        else:
            is_complete = False


        try:
            anneescolaire=SessionYearModel.objects.get(id=anneescolaire_id)
            print(SessionYearModel.nom)
            
            anneescolaire.nom=anneescolaire_name
            anneescolaire.session_start_year=session_start_year
            anneescolaire.session_end_year=session_end_year
            anneescolaire.is_complete=is_complete
            anneescolaire.save()
            messages.success(request,"Successfully Edited Session Year")
            return HttpResponseRedirect(reverse("edit_anneescolaire",kwargs={"anneescolaire_id":anneescolaire_id}))
        except Exception as e:
            messages.error(request,f"Failed to Edit Session Year: {str(e)}")
            return HttpResponseRedirect(reverse("edit_anneescolaire",kwargs={"anneescolaire_id":anneescolaire_id}))


def edit_periode(request,periode_id):
    request.session['periode_id']=periode_id
    periode=Periode.objects.get(id=periode_id)
    form=EditPeriodeForm()
    form.fields['annee_scolaire'].initial=periode.annee_scolaire.id
    return render(request,"hod_template/edit_periode_template.html",{"form":form,"id":periode_id})

def edit_periode_save(request):
    if request.method!="POST":
        return HttpResponse("<h2>Method Not Allowed</h2>")
    else:
        periode_id=request.session.get("periode_id")
        if periode_id==None:
            return HttpResponseRedirect(reverse("manage_periode"))

        form=EditPeriodeForm(request.POST)
        if form.is_valid():
            periode_name = form.cleaned_data["nom"]
            session_year_id=form.cleaned_data["annee_scolaire"]


            try:

                periode=Periode.objects.get(id=periode_id)
                periode.periode_name=periode_name
                session_year=SessionYearModel.objects.get(id=session_year_id)
                periode.annee_scolaire=session_year
                periode.save()
                del request.session['periode_id']
                messages.success(request,"Successfully Edited Periode")
                return HttpResponseRedirect(reverse("edit_periode",kwargs={"periode_id":periode_id}))
            except Exception as e:
                messages.error(request,f"Failed to Edit Periode : {str(e)}")
                return HttpResponseRedirect(reverse("edit_periode",kwargs={"periode_id":periode_id}))
        else:
            form=EditPeriodeForm(request.POST)
            student=Students.objects.get(admin=periode_id)
            return render(request,"hod_template/edit_periode_template.html",{"form":form,"id":periode_id,"username":student.admin.username})


def edit_categorie_matiere(request,categorie_matiere_id):
    categorie_matiere=CategorieMatiere.objects.get(id=categorie_matiere_id)
    return render(request,"hod_template/edit_categorie_matiere_template.html",{"categorie_matiere":categorie_matiere,"id":categorie_matiere_id})

def edit_categorie_matiere_save(request):
    if request.method!="POST":
        return HttpResponse("<h2>Method Not Allowed</h2>")
    else:
        categorie_matiere_id=request.POST.get("categorie_matiere_id")
        categorie_name=request.POST.get("categorie_matiere_name")

        try:
            categorie=CategorieMatiere.objects.get(id=categorie_matiere_id)
            print(Classes.classe_name)
            categorie.nom=categorie_name
            categorie.save()
            messages.success(request,"Successfully Edited Catégorie")
            return HttpResponseRedirect(reverse("edit_categorie_matiere",kwargs={"categorie_matiere_id":categorie_matiere_id}))
        except Exception as e:
            messages.error(request,f"Failed to Edit Catégorie: {str(e)}")
            return HttpResponseRedirect(reverse("edit_categorie_matiere",kwargs={"categorie_matiere_id":categorie_matiere_id}))

def edit_classe(request,classe_id):
    classe=Classes.objects.get(id=classe_id)
    professeurs=Professeurs.objects.all()
    return render(request,"hod_template/edit_classe_template.html",{"classe":classe,"id":classe_id,"professeurs":professeurs})

def edit_classe_save(request):
    if request.method!="POST":
        return HttpResponse("<h2>Method Not Allowed</h2>")
    else:
        classe_id=request.POST.get("classe_id")
        classe_name=request.POST.get("classe")
        professeur_id=request.POST.get("titulaire")
        professeur=Professeurs.objects.get(id=professeur_id)

        try:
            classe=Classes.objects.get(id=classe_id)
            print(Classes.classe_name)
            classe.classe_name=classe_name
            classe.titulaire=professeur
            classe.save()
            messages.success(request,"Successfully Edited Classe")
            return HttpResponseRedirect(reverse("edit_classe",kwargs={"classe_id":classe_id}))
        except Exception as e:
            messages.error(request,f"Failed to Edit Classe: {str(e)}")
            return HttpResponseRedirect(reverse("edit_classe",kwargs={"classe_id":classe_id}))


def manage_session(request):
    return render(request,"hod_template/manage_session_template.html")

def add_session_save(request):
    if request.method!="POST":
        return HttpResponseRedirect(reverse("manage_session"))
    else:
        session_start_year=request.POST.get("session_start")
        session_end_year=request.POST.get("session_end")

        try:
            sessionyear=SessionYearModel(session_start_year=session_start_year,session_end_year=session_end_year)
            sessionyear.save()
            messages.success(request, "Successfully Added Session")
            return HttpResponseRedirect(reverse("manage_session"))
        except:
            messages.error(request, "Failed to Add Session")
            return HttpResponseRedirect(reverse("manage_session"))

@csrf_exempt
def check_email_exist(request):
    email=request.POST.get("email")
    user_obj=CustomUser.objects.filter(email=email).exists()
    if user_obj:
        return HttpResponse(True)
    else:
        return HttpResponse(False)

@csrf_exempt
def check_username_exist(request):
    username=request.POST.get("username")
    user_obj=CustomUser.objects.filter(username=username).exists()
    if user_obj:
        return HttpResponse(True)
    else:
        return HttpResponse(False)

def professeur_feedback_message(request):
    feedbacks=FeedBackProfesseurs.objects.all()
    return render(request,"hod_template/professeur_feedback_template.html",{"feedbacks":feedbacks})

def student_feedback_message(request):
    feedbacks=FeedBackStudent.objects.all()
    return render(request,"hod_template/student_feedback_template.html",{"feedbacks":feedbacks})

@csrf_exempt
def student_feedback_message_replied(request):
    feedback_id=request.POST.get("id")
    feedback_message=request.POST.get("message")

    try:
        feedback=FeedBackStudent.objects.get(id=feedback_id)
        feedback.feedback_reply=feedback_message
        feedback.save()
        return HttpResponse("True")
    except:
        return HttpResponse("False")

@csrf_exempt
def professeur_feedback_message_replied(request):
    feedback_id=request.POST.get("id")
    feedback_message=request.POST.get("message")

    try:
        feedback=FeedBackProfesseurs.objects.get(id=feedback_id)
        feedback.feedback_reply=feedback_message
        feedback.save()
        return HttpResponse("True")
    except:
        return HttpResponse("False")

def professeur_leave_view(request):
    leaves=LeaveReportProfesseur.objects.all()
    return render(request,"hod_template/professeur_leave_view.html",{"leaves":leaves})

def student_leave_view(request):
    leaves=LeaveReportStudent.objects.all()
    return render(request,"hod_template/student_leave_view.html",{"leaves":leaves})

def student_approve_leave(request,leave_id):
    leave=LeaveReportStudent.objects.get(id=leave_id)
    leave.leave_status=1
    leave.save()
    return HttpResponseRedirect(reverse("student_leave_view"))

def student_disapprove_leave(request,leave_id):
    leave=LeaveReportStudent.objects.get(id=leave_id)
    leave.leave_status=2
    leave.save()
    return HttpResponseRedirect(reverse("student_leave_view"))


def professeur_approve_leave(request,leave_id):
    leave=LeaveReportProfesseur.objects.get(id=leave_id)
    leave.leave_status=1
    leave.save()
    return HttpResponseRedirect(reverse("professeur_leave_view"))

def professeur_disapprove_leave(request,leave_id):
    leave=LeaveReportProfesseur.objects.get(id=leave_id)
    leave.leave_status=2
    leave.save()
    return HttpResponseRedirect(reverse("professeur_leave_view"))

def admin_view_attendance(request):
    matieres=Matieres.objects.all()
    session_year_id=SessionYearModel.objects.all()
    return render(request,"hod_template/admin_view_attendance.html",{"matieres":matieres,"session_year_id":session_year_id})

@csrf_exempt
def admin_get_attendance_dates(request):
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
def admin_get_attendance_student(request):
    attendance_date=request.POST.get("attendance_date")
    attendance=Attendance.objects.get(id=attendance_date)

    attendance_data=AttendanceReport.objects.filter(attendance_id=attendance)
    list_data=[]

    for student in attendance_data:
        data_small={"id":student.student_id.admin.id,"name":student.student_id.admin.first_name+" "+student.student_id.admin.last_name,"status":student.status}
        list_data.append(data_small)
    return JsonResponse(json.dumps(list_data),content_type="application/json",safe=False)

def admin_profile(request):
    user=CustomUser.objects.get(id=request.user.id)
    return render(request,"hod_template/admin_profile.html",{"user":user})

def admin_profile_save(request):
    if request.method!="POST":
        return HttpResponseRedirect(reverse("admin_profile"))
    else:
        first_name=request.POST.get("first_name")
        last_name=request.POST.get("last_name")
        password=request.POST.get("password")
        try:
            customuser=CustomUser.objects.get(id=request.user.id)
            customuser.first_name=first_name
            customuser.last_name=last_name
            # if password!=None and password!="":
            #     customuser.set_password(password)
            customuser.save()
            messages.success(request, "Successfully Updated Profile")
            return HttpResponseRedirect(reverse("admin_profile"))
        except:
            messages.error(request, "Failed to Update Profile")
            return HttpResponseRedirect(reverse("admin_profile"))

def admin_send_notification_student(request):
    students=Students.objects.all()
    return render(request,"hod_template/student_notification.html",{"students":students})

def admin_send_notification_professeur(request):
    professeurs=Professeurs.objects.all()
    return render(request,"hod_template/professeur_notification.html",{"professeurs":professeurs})

@csrf_exempt
def send_student_notification(request):
    id=request.POST.get("id")
    message=request.POST.get("message")
    student=Students.objects.get(admin=id)
    token=student.fcm_token
    url="https://fcm.googleapis.com/fcm/send"
    body={
        "notification":{
            "title":"Student Management System",
            "body":message,
            "click_action": "https://studentmanagementsystem22.herokuapp.com/student_all_notification",
            "icon": "http://studentmanagementsystem22.herokuapp.com/static/dist/img/user2-160x160.jpg"
        },
        "to":token
    }
    headers={"Content-Type":"application/json","Authorization":"key=SERVER_KEY_HERE"}
    data=requests.post(url,data=json.dumps(body),headers=headers)
    notification=NotificationStudent(student_id=student,message=message)
    notification.save()
    print(data.text)
    return HttpResponse("True")

@csrf_exempt
def send_professeur_notification(request):
    id=request.POST.get("id")
    message=request.POST.get("message")
    professeur=Professeurs.objects.get(admin=id)
    token=professeur.fcm_token
    url="https://fcm.googleapis.com/fcm/send"
    body={
        "notification":{
            "title":"Student Management System",
            "body":message,
            "click_action":"https://studentmanagementsystem22.herokuapp.com/professeur_all_notification",
            "icon":"http://studentmanagementsystem22.herokuapp.com/static/dist/img/user2-160x160.jpg"
        },
        "to":token
    }
    headers={"Content-Type":"application/json","Authorization":"key=SERVER_KEY_HERE"}
    data=requests.post(url,data=json.dumps(body),headers=headers)
    notification=NotificationProfesseurs(professeur_id=professeur,message=message)
    notification.save()
    print(data.text)
    return HttpResponse("True")

def list_de_note_classe(request, classe_id):
    classe = get_object_or_404(Classes, pk=classe_id)
    
    annee_scolaire_id = request.GET.get('annee_scolaire', None)
    if annee_scolaire_id:
        annee_scolaire = get_object_or_404(SessionYearModel, pk=annee_scolaire_id)
    else:
        annee_scolaire = SessionYearModel.objects.filter(is_complete=False).first()

    eleves = Students.objects.filter(classe_id=classe, annee_scolaire=annee_scolaire).order_by('admin__first_name')
    
    buffer = BytesIO()

    # Ajuster les marges pour réduire l'espace vide
    doc = SimpleDocTemplate(buffer, pagesize=letter,
                            rightMargin=inch/2, leftMargin=inch/2,
                            topMargin=inch/2, bottomMargin=inch/2)

    col_widths = [30, 150, 200, 60, 60, 60]
    table_data = [['N°', 'NOM', 'PRENOM', 'Notes de\nClasse', 'Devoir', 'Compo']] + \
                 [[str(i), eleve.admin.first_name, eleve.admin.last_name] for i, eleve in enumerate(eleves, start=1)]
    table = Table(table_data, colWidths=col_widths, rowHeights=None)

    style = TableStyle([('BACKGROUND', (0, 0), (-1, 0), colors.gray),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                        ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
                        ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                        ('GRID', (0, 0), (-1, -1), 1, colors.black)])

    table.setStyle(style)

    elements = []
    heading_style = getSampleStyleSheet()['Heading2']
    heading_style.alignment = 1
    elements.append(Paragraph("LYCÉE DE BLITTA", heading_style))
    elements.append(Paragraph("Matière: "))
    elements.append(Paragraph("Coefficient: "))
    elements.append(Paragraph("Professeur: "))
    elements.append(Paragraph("Fiche de notes de la Classe de " + classe.classe_name, getSampleStyleSheet()['Heading1']))
    elements.append(table)
    footing_style = getSampleStyleSheet()['Heading3']
    footing_style.alignment = 2
    elements.append(Paragraph("Fait à BLITTA le : ", footing_style))
    elements.append(Paragraph("   ", footing_style))
    elements.append(Paragraph("   ", footing_style))
    elements.append(Paragraph("Signature", footing_style))

    doc.build(elements)

    pdf = buffer.getvalue()
    buffer.close()

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="Fiche de notes de la classe de {classe.classe_name}.pdf"'
    response.write(pdf)
    return response


def list_eleve_classe_generate_pdf(request, classe_id):
    # Récupérer vos données depuis votre modèle ou toute autre source
   
    classe = get_object_or_404(Classes, pk=classe_id)
    
    annee_scolaire_id = request.GET.get('annee_scolaire', None)
    if annee_scolaire_id:
        annee_scolaire = get_object_or_404(SessionYearModel, pk=annee_scolaire_id)
    else:
        annee_scolaire = SessionYearModel.objects.filter(is_complete=False).first()

    eleves = Students.objects.filter(classe_id=classe, annee_scolaire=annee_scolaire).order_by('admin__first_name')
    

    # Créer un objet BytesIO pour stocker le PDF
    buffer = BytesIO()

    # Créer un SimpleDocTemplate pour gérer le document PDF
    doc = SimpleDocTemplate(buffer, pagesize=letter)

    # Créer un tableau pour les données des élèves
    col_widths = [20, 110, 135, 80, 80, 40, 30, 40, 55]

    table_data = [['N°', 'NOM', 'PRENOM', 'MATRICULE', 'Dte Naissance', 'SEX', 'STA', 'APT', 'CONTACT']] + [
        [
            str(i),
            eleve.admin.first_name,
            eleve.admin.last_name,
            eleve.numero_matricule,
            eleve.date_naissance.strftime("%d-%m-%Y"),  # format jj-mm-yyyy
            eleve.gender,
            eleve.statut,
            eleve.aptitude_sport,
            eleve.contact_parent
        ]
        for i, eleve in enumerate(eleves, start=1)
    ]

    table = Table(table_data, colWidths=col_widths, rowHeights=None)

    # Appliquer un style au tableau
    style = TableStyle([('BACKGROUND', (0, 0), (-1, 0), colors.gray),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                        ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
                        ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                        ('GRID', (0, 0), (-1, -1), 1, colors.black)])

    table.setStyle(style)

    # Ajouter le tableau au document
    elements = []
    # header_text = [
    #     "MINISTERE DES ENSEIGNEMENTS PRIMAIRE,",
    #     "SECONDAIRE, TECHNIQUE ET L'ARTISANAT",
    #     # ... autres lignes du header ...
    # ]

    # for line in header_text:
    #     elements.append(Paragraph(line, getSampleStyleSheet()['BodyText']))

    #  # Ajouter l'image
    # image_path = finders.find('assets/default/img/logo.jpg')
    # img = Image(image_path, width=100, height=110)
    # elements.append(img)
    heading_style = getSampleStyleSheet()['Heading2']
    heading_style.alignment = 1  # 0=Left, 1=Center, 2=Right
    elements.append(Paragraph("LYCÉE DE BLITTA", heading_style))
    elements.append(Paragraph("Liste des élèves de la Classe de " + classe.classe_name, getSampleStyleSheet()['Heading1']))
    elements.append(table)
    elements.append(Paragraph("TITULAIRE: "+ classe.titulaire.admin.first_name, heading_style))
    

    # Générer le PDF
    doc.build(elements)

    # Récupérer le contenu du buffer
    pdf = buffer.getvalue()
    buffer.close()

    # Retourner le PDF en tant que réponse HTTP pour le téléchargement ou l'affichage
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="Liste des eleves de la classe de {classe.classe_name}.pdf"'
    response.write(pdf)
    return response


def generate_professeur_list_pdf(request):
    # Récupérer vos données depuis votre modèle ou toute autre source
    profs = Professeurs.objects.all().order_by("admin__first_name")  # Remplacez YourModel par le nom de votre modèle
    
    
    # Créer un objet BytesIO pour stocker le PDF
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)

    # Créer un tableau pour les données des élèves
    col_widths = [30, 200, 200, 100]
    table_data = [['N°', 'NOM', 'PRENOM', 'Nombres d\'élèves']] + \
                 [[str(i), prof.admin.first_name, prof.admin.last_name, prof.nombre_eleves_enseignes()] for i, prof in enumerate(profs, start=1)]
    table = Table(table_data, colWidths=col_widths, rowHeights=None)

    # Appliquer un style au tableau
    style = TableStyle([('BACKGROUND', (0, 0), (-1, 0), colors.gray),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                        ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
                        ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                        ('GRID', (0, 0), (-1, -1), 1, colors.black)])

    table.setStyle(style)

    # Ajouter le tableau au document
    elements = []
    heading_style = getSampleStyleSheet()['Heading2']
    heading_style.alignment = 1  # 0=Left, 1=Center, 2=Right
    elements.append(Paragraph("LYCÉE DE BLITTA", heading_style))
    elements.append(Paragraph("Liste des Professeurs ", getSampleStyleSheet()['Heading1']))
    elements.append(table)
    

    # Générer le PDF
    doc.build(elements)

    # Récupérer le contenu du buffer
    pdf = buffer.getvalue()
    buffer.close()

    # Retourner le PDF en tant que réponse HTTP pour le téléchargement ou l'affichage
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="list-prof.pdf"'
    response.write(pdf)
    return response




def calculer_moyenne(evaluation_classe, devoir, composition):
    return (((evaluation_classe + devoir) / 2) + composition) / 2



def add_note_classe(request, classe_id):
    classe = get_object_or_404(Classes, pk=classe_id)
    matieres = Matieres.objects.filter(classe_id=classe)
    annee_scolaire = SessionYearModel.get_current_session()
    eleves = Students.objects.filter(classe_id=classe, annee_scolaire=annee_scolaire).order_by("admin__first_name")
    trimestres = Periode.objects.filter(annee_scolaire=annee_scolaire)
    return render(request,"hod_template/Add_note_classe.html",
                  {
                    "matieres":matieres,
                    "classe":classe,
                    "eleves":eleves,
                    "trimestres":trimestres,
                 })

def add_note_save(request):
    if request.method!="POST":
        return HttpResponse("<h2>Method Not Allowed</h2>")
    else:
        
        matiere_name=request.POST.get("matiere_name")
        classe_id=request.POST.get("classe")
        coefficient=request.POST.get("coefficient")
        categorie_id=request.POST.get("categorie")
        categorie=CategorieMatiere.objects.get(id=categorie_id)
        classe=Classes.objects.get(id=classe_id)
        professeur_id=request.POST.get("professeur")
        professeur=Professeurs.objects.get(id=professeur_id)

        try:
            matiere=Matieres(matiere_name=matiere_name,classe_id=classe,professeur_id=professeur,categorie=categorie,coefficient=coefficient)
            matiere.save()
            messages.success(request,"Successfully Added Matiere")
            return HttpResponseRedirect(reverse("add_note_classe"))
        except Exception as e:
            messages.error(request,f"Failed to Add Matiere: {str(e)}")
            return HttpResponseRedirect(reverse("add_note_classe"))

def remplir_rang_matiere():
    # Récupérer toutes les notes
    notes = Note.objects.all()

    for note in notes:
        # Vérifier si le champ rang_matiere est vide
        if note.rang_matiere is None:
            # Calculer et attribuer le rang
            note.attribuer_rang_matiere()
            note.save()

    
def add_note(request, classe_id):
    classe = get_object_or_404(Classes, pk=classe_id)
    matieres = Matieres.objects.filter(classe_id=classe)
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
        matiere = Matieres.objects.get(pk=matiere_id)
        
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
            # Dans votre boucle : for eleve in eleves:
            for eleve in eleves:
                # Condition : Si c'est de l'EPS et que l'élève est inapte, on saute l'enregistrement
                if matiere.matiere_name == "EPS" and eleve.aptitude_sport == "Inapte":
                    continue 
                
                evaluation_classe = request.POST.get(f"evaluation_classe_{eleve.id}")
                devoir = request.POST.get(f"devoir_{eleve.id}")
                composition = request.POST.get(f"composition_{eleve.id}")
                
                # On vérifie quand même qu'on a reçu des données (sécurité)
                if evaluation_classe is not None:
                    note = Note.objects.create(
                        eleve=eleve,
                        matiere=matiere,
                        coefficient=matiere.coefficient,
                        numero_matiere=numero_matiere,
                        evaluation_classe=evaluation_classe,
                        devoir=devoir,
                        composition=composition,
                        trimestre=trimestre  
                    )
                    notes_created.append(note)
                
                # Calculer la moyenne de la matière
                # note.calculer_moyenne_matiere()

                # Attribuer le rang dans la matière
                # note.attribuer_rang_matiere()
            
            # Un seul message de succès après avoir créé toutes les notes
            messages.success(request, f"Les notes de {matiere.matiere_name} ont été ajoutées avec succès pour {len(notes_created)} élèves!")
            
        # Mettre à jour l'état des matières
        for matiere in matieres:
            matiere.possede_deja_notes = Note.objects.filter(matiere=matiere, trimestre=trimestre).exists()

        # Effectuer les calculs de moyenne trimestrielle et annuelle
        # for eleve in eleves:
        #     # Calculer la moyenne trimestrielle pour l'élève
        #     eleve.calculer_moyenne_par_periode(trimestre)

        #     # Attribuer le rang trimestriel
        #     eleve.attribuer_rang_par_periode(trimestre)

        #     # Calculer la moyenne annuelle pour l'élève
        #     eleve.calculer_moyenne_annuelle(annee_scolaire)

        #     # Attribuer le rang annuel
        #     eleve.attribuer_rang_annuel(annee_scolaire)
    
    # marquer les matières avec des notes déjà existantes
    if trimestre:
        for matiere in matieres:
            matiere.possede_deja_notes = Note.objects.filter(matiere=matiere, trimestre=trimestre).exists()

    return render(request, 'hod_template/Add_note.html', {
        'classe': classe, 
        'eleves': eleves, 
        'matieres': matieres, 
        'trimestres': trimestres, 
        'selected_trimestre_id': trimestre_id,
        'selected_trimestre': trimestre,  # Ajouté pour l'affichage dans le template
    })

 
   
def add_note_Examen(request, examen_blanc_id):
    examen_blanc = get_object_or_404(ExamenBlanc, pk=examen_blanc_id)
    classe_concerne = examen_blanc.classes_concernees.all().first()
    matieres = Matieres.objects.filter(classe_id=classe_concerne)
    eleves = NumeroTableExamen.objects.filter(examen_blanc=examen_blanc).order_by("numero_table")
    
    
    if request.method == "POST":
        matiere_id = request.POST.get("matiere")
        matiere = Matieres.objects.get(pk=matiere_id)
        
        examen_id = request.POST.get("examen")
       
        examen = ExamenBlanc.objects.get(nom=examen_id)
        
        
        existing_note = ExamenNote.objects.filter(
            matiere=matiere,
            examen=examen_blanc  # Utiliser l'instance du trimestre ici
        ).first()

        if existing_note:
            messages.error(request, f"Une note existe déjà pour {matiere.matiere_name} pour cet Examen.")
        else:
            for eleve in eleves:
                numero_matiere = request.POST.get('numero_matiere')
                note = request.POST.get(f"note_{eleve}")
                
                coefficient_matiere = matiere.coefficient
                print(f"examen : {examen}")
                print(f"matiere : {matiere}")
                print(f"coefficient : {coefficient_matiere}")
                print(f"numero_table_eleve : {eleve}")
                print(f"numero_matiere : {numero_matiere}")
                print(f"note : {note}")
            
                note = ExamenNote.objects.create(
                    examen=examen,
                    matiere=matiere,
                    coefficient=coefficient_matiere,
                    numero_table_eleve=eleve,
                    numero_matiere=numero_matiere,
                    note=note,
                )
                note.save()
                # Attribuer le rang dans la matière
                note.attribuer_rang_matiere()
            
            messages.success(request, "Les notes ont été ajoutées et les calculs effectués avec succès!")
                

                
        for matiere in matieres:
            matiere.possede_deja_notes = ExamenNote.objects.filter(matiere=matiere, examen=examen_blanc).exists()

        

        
    return render(request, 'hod_template/Add_note_Examen.html', { 
                                                          'matieres': matieres,
                                                          'examen_blanc':examen_blanc,
                                                           'eleves':eleves,
                                                          })

def add_note1(request, classe_id):
    classe = get_object_or_404(Classes, pk=classe_id)
    matieres = Matieres.objects.filter(classe_id=classe)
    annee_scolaire = SessionYearModel.get_current_session()
    eleves = Students.objects.filter(classe_id=classe, annee_scolaire=annee_scolaire).order_by("admin__first_name")
    trimestres = Periode.objects.filter(annee_scolaire=annee_scolaire)

    if request.method == "POST":
        trimestre_id = request.POST.get("trimestre")
        matiere_id = request.POST.get("matiere")
        matiere = Matieres.objects.get(pk=matiere_id)
        numero_matiere = request.POST.get('numero_matiere')
        # Récupérer l'instance du trimestre
        trimestre = Periode.objects.get(id=trimestre_id)
        
        existing_note = Note.objects.filter(
            matiere=matiere,
            trimestre=trimestre
        ).first()

        if existing_note:
            messages.error(request, f"Une note existe déjà pour {matiere.matiere_name} pour ce trimestre.")
        else:
            for eleve in eleves:
                
                
                # Validation et gestion des valeurs vides
                evaluation_classe = request.POST.get(f"evaluation_classe_{eleve.id}")
                devoir = request.POST.get(f"devoir_{eleve.id}")
                composition = request.POST.get(f"composition_{eleve.id}")
                
                # Convertir les champs en décimal et gérer les valeurs vides
                try:
                    numero_matiere = int(numero_matiere) if numero_matiere else 1
                    evaluation_classe = float(evaluation_classe) if evaluation_classe else 0.0
                    devoir = float(devoir) if devoir else 0.0
                    composition = float(composition) if composition else 0.0
                except ValueError:
                    messages.error(request, f"Les valeurs pour {eleve.admin.first_name} {eleve.admin.last_name} doivent être des nombres décimaux.")
                    continue
                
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
                note.save()
                messages.success(request, "Les notes ont été ajoutées et les calculs effectués avec succès!")
                
                # Calculer la moyenne de la matière
                note.calculer_moyenne_matiere()

                # Attribuer le rang dans la matière
                note.attribuer_rang_matiere()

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

    return render(request, 'hod_template/Add_note.html', {'classe': classe, 'eleves': eleves, 'matieres': matieres, 'trimestres': trimestres})

def attribuer_rang_matiere(matiere, trimestre):
    # Récupérer les notes pour la matière et le trimestre donnés
    notes = Note.objects.filter(matiere=matiere, trimestre=trimestre).order_by('-moyenne_matiere')
    
    rang = 1
    for note in notes:
        note.rang_matiere = rang
        note.save()
        rang += 1
        
def attribuer_rang_matiere_examen(examen, matiere):
    # Récupérer les notes pour la matière et le trimestre donnés
    notes = ExamenNote.objects.filter(matiere=matiere, examen=examen).order_by('-note')
    
    rang = 1
    for note in notes:
        note.rang_matiere = rang
        note.save()
        rang += 1

from django.db.models import OuterRef, Subquery, DecimalField, IntegerField, F, Value
from django.db.models.functions import Coalesce, Cast
from decimal import Decimal

def view_note_Examen(request, examen_blanc_id):
    examen_blanc = get_object_or_404(ExamenBlanc, pk=examen_blanc_id)
    classe_concerne = examen_blanc.classes_concernees.all().first()
    matieres = Matieres.objects.filter(classe_id=classe_concerne)
    eleves = NumeroTableExamen.objects.filter(examen_blanc=examen_blanc).order_by("numero_table")
    
    matiere_id = request.GET.get('matiere', None)
    if matiere_id:
        matiere_selected = get_object_or_404(Matieres, pk=matiere_id)
    else:
        matiere_selected = matieres.first()

    for matiere in matieres:
        matiere.possede_deja_notes = ExamenNote.objects.filter(matiere=matiere, examen=examen_blanc).exists()

    # Calculer les rangs
    attribuer_rang_matiere_examen(examen_blanc, matiere_selected)

    # Subquery pour obtenir les notes
    notes_subquery = ExamenNote.objects.filter(
        matiere=matiere_selected,
        examen=examen_blanc,
        numero_table_eleve=OuterRef('pk')
    ).values('id', 'note', 'rang_matiere')[:1]

    # Annotation des élèves avec leurs notes
    eleves = eleves.annotate(
        note_id=Subquery(notes_subquery.values('id')),
        note=Coalesce(Subquery(notes_subquery.values('note')), Value(0, output_field=DecimalField(max_digits=5, decimal_places=2))),
        rang_matiere=Coalesce(Subquery(notes_subquery.values('rang_matiere')), Value(0, output_field=IntegerField()))
    )
    notes = ExamenNote.objects.filter(examen=examen_blanc, matiere=matiere_selected)

    return render(request, 'hod_template/view_note_Examen.html', {
        'examen_blanc': examen_blanc,
        'eleves': eleves,
        'matieres': matieres,
        'matiere_selected': matiere_selected,
        'notes': notes,
    })

def create_note_examen(request, numero_table_id):
    if request.method == 'POST':
        matiere_id = request.GET.get('matiere')
        examen_blanc_id = request.GET.get('examen')
        
        try:
            numero_table_eleve = NumeroTableExamen.objects.get(pk=numero_table_id)
            matiere = Matieres.objects.get(pk=matiere_id)
            examen = ExamenBlanc.objects.get(pk=examen_blanc_id)
            
            note_value = request.POST.get('note')
            coefficient = request.POST.get('coefficient', 1)
            
            # Créer la note
            note = ExamenNote.objects.create(
                examen=examen,
                numero_table_eleve=numero_table_eleve,
                matiere=matiere,
                coefficient=Decimal(coefficient),
                note=Decimal(note_value)
            )
            
            # Attribuer le rang
            note.attribuer_rang_matiere()
            
            messages.success(request, "Note ajoutée avec succès!")
        except Exception as e:
            messages.error(request, f"Erreur lors de l'ajout: {str(e)}")
        
        return redirect('view_note_Examen', examen_blanc_id=examen_blanc_id)
    
    return redirect('view_note_Examen', examen_blanc_id=examen_blanc_id)

def edit_note_examen(request, note_id):
    if request.method == 'POST':
        try:
            note = ExamenNote.objects.get(pk=note_id)
            nouvelle_note = request.POST.get('note')
            note.note = Decimal(nouvelle_note)
            note.save()
            
            # Recalculer le rang
            note.attribuer_rang_matiere()
            
            messages.success(request, "Note modifiée avec succès!")
        except Exception as e:
            messages.error(request, f"Erreur lors de la modification: {str(e)}")
        
        return redirect('view_note_Examen', examen_blanc_id=note.examen.id)
    
    return redirect('view_note_Examen', examen_blanc_id=note.examen.id)

def delete_note_examen(request, note_id):
    try:
        note = ExamenNote.objects.get(pk=note_id)
        examen_id = note.examen.id
        note.delete()
        messages.success(request, "Note supprimée avec succès!")
    except Exception as e:
        messages.error(request, f"Erreur lors de la suppression: {str(e)}")
    
    return redirect('view_note_Examen', examen_blanc_id=examen_id)

def attribuer_rang_matiere_examen(examen_blanc, matiere):
    notes_matiere = ExamenNote.objects.filter(
        matiere=matiere,
        examen=examen_blanc
    ).order_by('-note')
    
    for index, note in enumerate(notes_matiere, start=1):
        note.rang_matiere = index
        note.save()


def view_note(request, classe_id=None):
    # Si classe_id est passé dans les paramètres GET
    if not classe_id:
        classe_id = request.GET.get('classe_id')
    
    classe = get_object_or_404(Classes, pk=classe_id)
    matieres = Matieres.objects.filter(classe_id=classe.id).order_by("matiere_name")
    annee_scolaire = SessionYearModel.get_current_session()
    eleves = Students.objects.filter(classe_id=classe, annee_scolaire=annee_scolaire).order_by("admin__first_name")
    trimestres = Periode.objects.filter(annee_scolaire=annee_scolaire)

    # Récupérer le trimestre depuis GET
    trimestre_id = request.GET.get('trimestre', None)
    if trimestre_id:
        trimestre_selected = get_object_or_404(Periode, pk=trimestre_id)
    else:
        # Par défaut, prendre le premier trimestre ouvert ou le premier tout court
        trimestre_ouvert = trimestres.filter(is_complete=False).first()
        if trimestre_ouvert:
            trimestre_selected = trimestre_ouvert
        else:
            trimestre_selected = trimestres.first()

    # Récupérer la matière depuis GET
    matiere_id = request.GET.get('matiere', None)
    if matiere_id:
        matiere_selected = get_object_or_404(Matieres, pk=matiere_id)
    else:
        matiere_selected = matieres.first() if matieres.exists() else None

    # Marquer les matières qui ont déjà des notes
    for matiere in matieres:
        matiere.possede_deja_notes = Note.objects.filter(
            matiere=matiere, 
            trimestre=trimestre_selected
        ).exists()

    # Calculer les rangs seulement si une matière est sélectionnée
    if matiere_selected:
        attribuer_rang_matiere(matiere_selected, trimestre_selected)

    # Préparer les données des élèves avec leurs notes
    if matiere_selected:
        notes_subquery = Note.objects.filter(
            matiere=matiere_selected,
            trimestre=trimestre_selected,
            eleve_id=OuterRef('pk')
        ).values('id', 'evaluation_classe', 'devoir', 'composition', 'moyenne_matiere', 'rang_matiere')[:1]

        eleves = eleves.annotate(
            note_id=Subquery(notes_subquery.values('id')),
            evaluation_classe=Coalesce(Subquery(notes_subquery.values('evaluation_classe')), Cast(0, output_field=DecimalField())),
            devoir=Coalesce(Subquery(notes_subquery.values('devoir')), Cast(0, output_field=DecimalField())),
            composition=Coalesce(Subquery(notes_subquery.values('composition')), Cast(0, output_field=DecimalField())),
            moyenne_matiere=Coalesce(Subquery(notes_subquery.values('moyenne_matiere')), Cast(0, output_field=DecimalField())),
            rang_matiere=Coalesce(Subquery(notes_subquery.values('rang_matiere')), Cast(0, output_field=IntegerField()))
        )
        notes = Note.objects.filter(trimestre=trimestre_selected, matiere=matiere_selected)
    else:
        notes = Note.objects.none()

    context = {
        'classe': classe,
        'eleves': eleves,
        'matieres': matieres,
        'matiere_selected': matiere_selected,
        'trimestres': trimestres,
        'trimestre_selected': trimestre_selected,
        'notes': notes,
    }
    
    return render(request, 'hod_template/view_note.html', context)


def edit_note(request, note_id):
    note = get_object_or_404(Note, pk=note_id)
    classe_id = note.eleve.classe_id.id  # Obtenir le classe_id depuis l'élève lié à la note

    if request.method == 'POST':
        note.evaluation_classe = request.POST.get('evaluation_classe')
        note.devoir = request.POST.get('devoir')
        note.composition = request.POST.get('composition')
        # note.calculer_moyenne_matiere()  # Assurez-vous que cette méthode existe
        note.save()
        
        # Calculer la moyenne de la matière
        # note.calculer_moyenne_matiere()

        # Attribuer le rang dans la matière
        # note.attribuer_rang_matiere()
        

        messages.success(request, "La note a été mise à jour avec succès.")
        return redirect('view_note', classe_id=classe_id)  # Redirection avec classe_id
    
    return redirect('view_note', classe_id=classe_id)  # Redirection avec classe_id



def edit_exam_note(request, note_id):
    note = get_object_or_404(ExamenNote, pk=note_id)
    classe_id = note.eleve.classe_id.id  # Obtenir le classe_id depuis l'élève lié à la note

    if request.method == 'POST':
        note.evaluation_classe = request.POST.get('evaluation_classe')
        note.devoir = request.POST.get('devoir')
        note.composition = request.POST.get('composition')
        # note.calculer_moyenne_matiere()  # Assurez-vous que cette méthode existe
        note.save()
        
        # Calculer la moyenne de la matière
        # note.calculer_moyenne_matiere()

        # Attribuer le rang dans la matière
        # note.attribuer_rang_matiere()
        

        messages.success(request, "La note a été mise à jour avec succès.")
        return redirect('view_note', classe_id=classe_id)  # Redirection avec classe_id
    
    return redirect('view_note', classe_id=classe_id)  # Redirection avec classe_id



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
        # note.calculer_moyenne_matiere()

        # Attribuer le rang dans la matière
        # note.attribuer_rang_matiere()
        # remplir_rang_matiere()


        messages.success(request, "La note a été ajoutée avec succès.")
        return redirect('view_note', classe_id=classe_id)

    return redirect('view_note', classe_id=classe_id)

def calculer_moyenne_par_periode(eleve, periode):
    notes = Note.objects.filter(eleve=eleve, trimestre=periode)
    if notes.exists():
        total = 0
        total_coefficients = 0
        
        for note in notes:
            moyenne_matiere = note.moyenne_matiere or 0
            coefficient = note.coefficient or 1  # Utilisez 1 comme coefficient par défaut s'il est None
            
            total += moyenne_matiere * coefficient
            total_coefficients += coefficient
        # Calculer la moyenne en toute sécurité
        moyenne = total / total_coefficients if total_coefficients > 0 else 0
        
        # Créer ou mettre à jour la moyenne pour cette période
        moyenne_obj, created = Moyenne.objects.update_or_create(
            eleve=eleve, 
            periode=periode, 
            defaults={'moyenne': moyenne}
        )
        return moyenne_obj
    return None

def attribuer_rang_par_periode_et_classe(periode, classe):
    moyennes = Moyenne.objects.filter(periode=periode, eleve__classe_id=classe).order_by('-moyenne')
    for index, moyenne in enumerate(moyennes):
        moyenne.rang = index + 1
        moyenne.save()
        
def attribuer_rang_examen(examen_blanc):
    moyennes = NumeroTableExamen.objects.filter(examen_blanc=examen_blanc).order_by('-moyenne')
    for index, moyenne in enumerate(moyennes):
        moyenne.rang = index + 1
        moyenne.save()

def calculer_moyenne_examen(numero_table_eleve, examen_blanc):
    notes = ExamenNote.objects.filter(examen=examen_blanc, numero_table_eleve=numero_table_eleve)
    if notes.exists():
        total = 0
        total_coefficients = 0
        
        for note in notes:
            moyenne_matiere = note.note or 0
            coefficient = note.coefficient or 1  # Utilisez 1 comme coefficient par défaut s'il est None
            
            total += moyenne_matiere * coefficient
            total_coefficients += coefficient
        # Calculer la moyenne en toute sécurité
        moyenne = total / total_coefficients if total_coefficients > 0 else 0
        
        # Créer ou mettre à jour la moyenne pour cette période
        moyenne_obj, created = NumeroTableExamen.objects.update_or_create(
            examen_blanc=examen_blanc, 
            numero_table=numero_table_eleve.numero_table, 
            defaults={'moyenne': moyenne}
        )
        return moyenne_obj
    return None

def view_exam_results(request, examen_blanc_id):
    examen_blanc = get_object_or_404(ExamenBlanc, pk=examen_blanc_id)
    classe_concerne = examen_blanc.classes_concernees.all().first()
    matieres = Matieres.objects.filter(classe_id=classe_concerne)
    eleves = NumeroTableExamen.objects.filter(examen_blanc=examen_blanc).order_by("rang")
    
    for matiere in matieres:
        matiere.possede_deja_notes = ExamenNote.objects.filter(matiere=matiere, examen=examen_blanc).exists()

    for numero_table_eleve in eleves:
        calculer_moyenne_examen(numero_table_eleve, examen_blanc)
        
    attribuer_rang_examen(examen_blanc)
    
    moyennes_classe = MoyenneExamen.objects.filter(examen=examen_blanc)
    moyenne_max = moyennes_classe.aggregate(Max('moyenne'))['moyenne__max']
    moyenne_min = moyennes_classe.aggregate(Min('moyenne'))['moyenne__min']
    moyenne_generale = moyennes_classe.aggregate(Avg('moyenne'))['moyenne__avg']
        
    # Annotation des élèves avec les moyennes des matières
    for eleve in eleves:
        eleve.moyennes_matieres = [
            eleve.examen_notes.filter(matiere=matiere, examen=examen_blanc).first()
            for matiere in matieres
        ]
        
    #eleves = sorted(eleves, key=lambda e: e.rang if e.rang is not None else float('inf'))
    #eleves = NumeroTableExamen.objects.filter(examen_blanc=examen_blanc).order_by("rang")
                    
    return render(request, 'hod_template/view_exam_results.html', {
        'examen_blanc': examen_blanc,
        'eleves': eleves,
        'matieres': matieres,
        'moyenne_max':moyenne_max,
        'moyenne_min':moyenne_min,
        'moyenne_generale':moyenne_generale
    })

def view_classe_results(request, classe_id):
    classe = get_object_or_404(Classes, pk=classe_id)
    annee_scolaire = SessionYearModel.get_current_session()
    eleves = Students.objects.filter(classe_id=classe, annee_scolaire=annee_scolaire)
    matieres = Matieres.objects.filter(classe_id=classe.id).order_by("matiere_name")
    trimestres = Periode.objects.filter(annee_scolaire=annee_scolaire)
    trimestre_selected = Periode.objects.filter(annee_scolaire=annee_scolaire).first()
    
    trimestre_id = request.GET.get('trimestre', None)
    if trimestre_id:
        trimestre_selected = get_object_or_404(Periode, pk=trimestre_id)
    else:
        trimestre_selected = Periode.objects.filter(annee_scolaire=annee_scolaire).first()
    

    for matiere in matieres:
        matiere.possede_deja_notes = Note.objects.filter(matiere=matiere, trimestre=trimestre_selected).exists()


    # Boucle pour s'assurer que les moyennes manquantes sont calculées
    for eleve in eleves:
        for matiere in matieres:
            notes = Note.objects.filter(eleve=eleve, matiere=matiere, trimestre=trimestre_selected)
            
            if notes.exists():
                total_moyenne = 0
                count = 0
                
                for note in notes:
                    # Calculer la moyenne de chaque note
                    moyenne_note = calculer_moyenne(
                        note.evaluation_classe,
                        note.devoir,
                        note.composition
                    )
                    total_moyenne += moyenne_note
                    count += 1
                
                # Calculer la moyenne globale
                moyenne_matiere = total_moyenne / count if count > 0 else 0

                # Nettoyer les doublons existants pour cette combinaison
                RangMatiere.objects.filter(
                    eleve=eleve,
                    matiere=matiere,
                    periode=trimestre_selected
                ).delete()

                # Créer une nouvelle entrée pour la combinaison
                RangMatiere.objects.create(
                    eleve=eleve,
                    matiere=matiere,
                    periode=trimestre_selected,
                    moyenne_matiere=moyenne_matiere
                )

     # Calculer les moyennes trimestrielles pour chaque élève
    for eleve in eleves:
        
        calculer_moyenne_par_periode(eleve, trimestre_selected)
    
    # Attribuer les rangs en fonction de la classe pour chaque période
    attribuer_rang_par_periode_et_classe(trimestre_selected, classe)

    # Récupérer les moyennes et les rangs pour chaque élève pour le template
    for eleve in eleves:
        moyenne_trimestre_obj = Moyenne.objects.filter(
            eleve=eleve,
            periode=trimestre_selected
        ).first()
        if moyenne_trimestre_obj:
            eleve.moyenne_trimestre = moyenne_trimestre_obj.moyenne
            eleve.rang_trimestre = moyenne_trimestre_obj.rang
        else:
            eleve.moyenne_trimestre = None
            eleve.rang_trimestre = None
           
    # Annotation des élèves avec les moyennes des matières
    for eleve in eleves:
        eleve.moyennes_matieres = [
            eleve.rangs_matiere.filter(matiere=matiere, periode=trimestre_selected).first()
            for matiere in matieres
        ]
    
    moyennes_classe = Moyenne.objects.filter(eleve__classe_id=classe, periode=trimestre_selected)
    moyenne_max = moyennes_classe.aggregate(Max('moyenne'))['moyenne__max']
    moyenne_min = moyennes_classe.aggregate(Min('moyenne'))['moyenne__min']
    moyenne_generale = moyennes_classe.aggregate(Avg('moyenne'))['moyenne__avg']
    
    eleve = eleves.first()
     # Calculer la moyenne annuelle si toutes les périodes ont des valeurs
    
    for periode in trimestres:
        try: 
            Moyenne.objects.get(eleve=eleve, periode=periode)
            toutes_periodes_avant=True
        except:
            toutes_periodes_avant = False
    
    eleves = sorted(eleves, key=lambda e: e.rang_trimestre if e.rang_trimestre is not None else float('inf'))
      
    return render(request, 'hod_template/view_classe_results.html', {
        'classe': classe,
        'eleves': eleves,
        'toutes_periodes_avant': toutes_periodes_avant,
        'matieres': matieres,
        'trimestres': trimestres,
        'trimestre_selected': trimestre_selected,
        'moyenne_max':moyenne_max,
        'moyenne_min':moyenne_min,
        'moyenne_generale':moyenne_generale
    })


def view_studen_results(request, trimestre_id, eleve_id):
    # ===============================
    # 1️⃣ Chargement des objets de base
    # ===============================
    eleve = get_object_or_404(Students, pk=eleve_id)
    trimestre = get_object_or_404(Periode, pk=trimestre_id)
    classe = eleve.classe_id
    
    # Utiliser l'année scolaire du trimestre plutôt que la session courante
    annee_scolaire = trimestre.annee_scolaire if hasattr(trimestre, 'annee_scolaire') else SessionYearModel.get_current_session()

    # ===============================
    # 2️⃣ Effectif de la classe (lecture simple)
    # ===============================
    effectif_classe = Students.objects.filter(classe_id=classe).count()

    # ===============================
    # 3️⃣ Notes avec toutes les relations nécessaires
    # ===============================
    notes = (
        Note.objects
        .filter(eleve=eleve, trimestre=trimestre)
        .select_related(
            'matiere',
            'matiere__categorie',
            'matiere__professeur_id',
            'matiere__professeur_id__admin'
        )
        .order_by('numero_matiere')
        .only(
            'evaluation_classe', 'devoir', 'composition',
            'coefficient', 'matiere__matiere_name',
            'matiere__categorie__nom',
            'matiere__professeur_id__admin__first_name',
            'matiere__professeur_id__admin__last_name'
        )
    )

    # ===============================
    # 4️⃣ Rangs par matière (déjà calculés)
    # ===============================
    rangs_matiere = {
        (rm.matiere_id, rm.eleve_id): rm.rang
        for rm in RangMatiere.objects.filter(
            eleve=eleve,
            periode=trimestre
        ).only('matiere_id', 'eleve_id', 'rang')
    }

    # Ajouter les rangs aux notes
    for note in notes:
        note.rang_matiere = rangs_matiere.get((note.matiere_id, eleve.id))
        
        # Calculs en lecture seule (sans sauvegarde)
        note.moyenne_note = (((note.evaluation_classe + note.devoir)/2) + note.composition) / 2
        note.moyenne_ponderee = note.moyenne_note * note.coefficient

    # ===============================
    # 5️⃣ Totaux (calcul en mémoire)
    # ===============================
    total_coefficients = sum(note.coefficient for note in notes)
    total_pondered = sum(note.moyenne_ponderee for note in notes)

    # ===============================
    # 6️⃣ Moyennes par catégorie (déjà pré-calculées)
    # ===============================
    moyennes_par_categorie_qs = (
        MoyenneCategorie.objects
        .filter(eleve=eleve, periode=trimestre)
        .select_related('categorie')
        .only('categorie__nom', 'moyenne')
    )
    
    moyennes_par_categorie = {
        mc.categorie.nom: mc.moyenne
        for mc in moyennes_par_categorie_qs
    }

    # ===============================
    # 7️⃣ Statistiques de la classe (OPTION 1 – rapide)
    # ===============================
    stats_classe = (
        StatsClasseTrimestre.objects
        .filter(classe=classe, trimestre=trimestre)
        .only('moyenne_max', 'moyenne_min', 'moyenne_generale')
        .first()
    )

    moyenne_max = stats_classe.moyenne_max if stats_classe else None
    moyenne_min = stats_classe.moyenne_min if stats_classe else None
    moyenne_generale = stats_classe.moyenne_generale if stats_classe else None

    # ===============================
    # 8️⃣ Moyenne trimestrielle + rang
    # ===============================
    moyenne_trimestre_obj = (
        Moyenne.objects
        .filter(eleve=eleve, periode=trimestre)
        .only('moyenne', 'rang')
        .first()
    )

    moyenne_trimestre = moyenne_trimestre_obj.moyenne if moyenne_trimestre_obj else None
    rang_trimestre = moyenne_trimestre_obj.rang if moyenne_trimestre_obj else None

    # ===============================
    # 9️⃣ Moyenne annuelle (si disponible)
    # ===============================
    moyenne_annuelle = (
        MoyenneAnnuelle.objects
        .filter(eleve=eleve, annee_scolaire=annee_scolaire)
        .only('moyenne', 'rang')
        .first()
    )

    # ===============================
    # 🔟 Gestion de l'impression PDF
    # ===============================
    if 'imprimer' in request.GET:
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="Bulletin_{eleve.admin.last_name}_{eleve.admin.first_name}.pdf"'

        doc = SimpleDocTemplate(response, pagesize=A4)
        elements = []
        styles = getSampleStyleSheet()

        # Titre et informations
        elements.append(Paragraph(f"Bulletin de {eleve.admin.first_name} {eleve.admin.last_name}", styles['Title']))
        elements.append(Paragraph(f"Classe : {classe.classe_name} | Trimestre : {trimestre.periode_name}", styles['Normal']))
        elements.append(Paragraph(f"Moyenne : {moyenne_trimestre} | Rang : {rang_trimestre}", styles['Normal']))
        
        if moyenne_max is not None:
            elements.append(Paragraph(f"Moyenne la plus élevée : {moyenne_max} | Moyenne la plus faible : {moyenne_min}", styles['Normal']))
        
        if moyenne_generale is not None:
            elements.append(Paragraph(f"Moyenne générale de la classe : {moyenne_generale}", styles['Normal']))

        # Tableau des notes
        data = [
            ['Matière', 'Éval.', 'Devoir', 'Comp.', 'Moy.', 'Coef.', 'Moy. Pond.', 'Rang', 'Observation', 'Professeur']
        ]
        
        for note in notes:
            moyenne_note = note.moyenne_note
            if moyenne_note <= 5:
                observation = 'FAIBLE'
            elif moyenne_note < 9:
                observation = 'INSUFFISANT'
            elif moyenne_note < 12:
                observation = 'PASSABLE'
            elif moyenne_note < 14:
                observation = 'ASSEZ BIEN'
            elif moyenne_note < 16:
                observation = 'BIEN'
            elif moyenne_note < 18:
                observation = 'TRÈS BIEN'
            else:
                observation = 'EXCELLENT'
            
            data.append([
                note.matiere.matiere_name,
                note.evaluation_classe,
                note.devoir,
                note.composition,
                round(moyenne_note, 2),
                note.coefficient,
                round(note.moyenne_ponderee, 2),
                note.rang_matiere or '',
                observation,
                f"{note.matiere.professeur_id.admin.first_name} {note.matiere.professeur_id.admin.last_name}",
            ])

        # Ligne des totaux
        data.append([
            'Totaux :', '', '', '', '', 
            round(total_coefficients, 2), 
            round(total_pondered, 2), 
            '', '', ''
        ])

        table = Table(data)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ]))
        elements.append(table)

        doc.build(elements)
        return response

    # ===============================
    # 📊 Préparation du contexte pour le template
    # ===============================
    context = {
        'classe': classe,
        'notes': notes,
        'eleve': eleve,
        'trimestre': trimestre,
        'total_coefficients': round(total_coefficients, 2),
        'total_pondered': round(total_pondered, 2),
        'moyenne_trimestre': moyenne_trimestre,
        'rang_trimestre': rang_trimestre,
        'moyenne_generale': moyenne_generale,
        'moyenne_min': moyenne_min,
        'moyenne_max': moyenne_max,
        'moyennes_par_categorie': moyennes_par_categorie,
        'moyenne_annuelle': moyenne_annuelle.moyenne if moyenne_annuelle else None,
        'rang_annuel': moyenne_annuelle.rang if moyenne_annuelle else None,
        'effectif_classe': effectif_classe,
    }

    return render(request, 'hod_template/view_studen_results.html', context)



from django.db.models import F, ExpressionWrapper, DecimalField
from django.db.models import F, ExpressionWrapper, DecimalField

from django.db.models import Sum, F, Window
from django.db.models.functions import Coalesce

from django.db.models import Sum, F, ExpressionWrapper, DecimalField
from django.db.models.functions import Coalesce, NullIf

def precompute_moyennes_categorie(trimestre, classe):
    # 1. Calcul des agrégats par élève et par catégorie
    # On groupe par élève et par le champ 'categorie' de la 'matiere'
    aggregates = (
        Note.objects
        .filter(trimestre=trimestre, eleve__classe_id=classe)
        .values('eleve_id', 'matiere__categorie_id')
        .annotate(
            total_points=Sum(F('moyenne_matiere') * F('coefficient')),
            total_coefs=Sum(F('coefficient')),
            moyenne_calculee=ExpressionWrapper(
                (F('total_points') * 1.0) / NullIf(F('total_coefs'), 0),
                output_field=DecimalField(max_digits=5, decimal_places=2)
            )
        )
    )

    # 2. Préparation des objets MoyenneCategorie
    moyennes_a_creer = [
        MoyenneCategorie(
            eleve_id=row['eleve_id'],
            categorie_id=row['matiere__categorie_id'],
            periode=trimestre,
            moyenne=row['moyenne_calculee'] or 0
        )
        for row in aggregates
    ]

    # 3. Nettoyage et insertion massive (Atomic pour SQLite)
    from django.db import transaction
    with transaction.atomic():
        MoyenneCategorie.objects.filter(
            periode=trimestre, 
            eleve__classe_id=classe
        ).delete()
        MoyenneCategorie.objects.bulk_create(moyennes_a_creer)
        
def precompute_rangs_categorie(trimestre, classe):
    from django.db import transaction
    
    # On récupère tout pour trier par catégorie puis par note
    moyennes = list(MoyenneCategorie.objects.filter(
        periode=trimestre, 
        eleve__classe_id=classe
    ).order_by('categorie_id', '-moyenne'))

    if not moyennes:
        return

    current_cat = None
    rank = 0
    for i, m in enumerate(moyennes):
        if m.categorie_id != current_cat:
            current_cat = m.categorie_id
            rank = 0
        
        if rank > 0 and m.moyenne == moyennes[i-1].moyenne and m.categorie_id == moyennes[i-1].categorie_id:
            m.rang = moyennes[i-1].rang
        else:
            m.rang = rank + 1
        rank += 1

    with transaction.atomic():
        MoyenneCategorie.objects.bulk_update(moyennes, ['rang'])

from django.db.models import F, ExpressionWrapper, DecimalField, Value
from django.db.models.functions import Coalesce

def precompute_notes_trimestre(trimestre, classe):
    # En utilisant 2.0 au lieu de 2, on force la division décimale
    calcul_moyenne = (
        ((Coalesce(F('evaluation_classe'), 0.0) + Coalesce(F('devoir'), 0.0)) / 2.0) 
        + Coalesce(F('composition'), 0.0)
    ) / 2.0

    Note.objects.filter(
        trimestre=trimestre,
        eleve__classe_id=classe
    ).update(
        moyenne_matiere=ExpressionWrapper(
            calcul_moyenne, 
            output_field=DecimalField(max_digits=5, decimal_places=2)
        ),
        note_ponderee=ExpressionWrapper(
            F('coefficient') * calcul_moyenne,
            output_field=DecimalField(max_digits=6, decimal_places=2)
        )
    )


from django.db.models import Sum, F, DecimalField, ExpressionWrapper
from django.db.models.functions import NullIf

from django.db.models import Sum, F, ExpressionWrapper, DecimalField
from django.db.models.functions import NullIf, Coalesce

def precompute_moyennes_eleves(trimestre, classe):
    aggregates = (
        Note.objects
        .filter(
            trimestre=trimestre,
            eleve__classe_id=classe
        )
        .values('eleve')
        .annotate(
            # Coalesce transforme le None en 0 si aucune note n'est trouvée
            t_notes=Coalesce(Sum('note_ponderee'), 0, output_field=DecimalField()),
            t_coef=Coalesce(Sum('coefficient'), 0, output_field=DecimalField()),
            calc_moyenne=ExpressionWrapper(
                F('t_notes') / NullIf(F('t_coef'), 0),
                output_field=DecimalField(max_digits=5, decimal_places=2)
            )
        )
    )

    moyennes = [
        Moyenne(
            eleve_id=row['eleve'],
            periode=trimestre,
            moyenne=row['calc_moyenne'] or 0  # Gère le cas où calc_moyenne est None
        )
        for row in aggregates
    ]

    # Utilisation d'une transaction atomique pour garantir l'intégrité
    from django.db import transaction
    with transaction.atomic():
        Moyenne.objects.filter(periode=trimestre, eleve__classe_id=classe).delete()
        Moyenne.objects.bulk_create(moyennes, batch_size=500)


from django.db.models import Window, F
from django.db.models.functions import Rank
from django.db.models import Count, Max, Min, Avg, Sum, F, Func, Value
from django.db.models.functions import Coalesce

def precompute_rangs_matiere(trimestre, classe):
    """
    Version optimisée et compatible SQLite pour calculer les rangs par matière
    """
    # Récupérer toutes les notes pour ce trimestre et classe
    # Utiliser explicitement l'ID si 'classe' est un objet
    classe_id = classe.id if hasattr(classe, 'id') else classe

    notes_queryset = Note.objects.filter(
        trimestre=trimestre,
        eleve__classe_id=classe_id  # <--- Correction ici
    ).select_related('eleve', 'matiere')

    # DEBUG: Vérifier si on récupère bien des notes
    print(f"=== DEBUG RANGS MATIERE: {notes_queryset.count()} notes trouvées pour la classe {classe_id}")
    
    if not notes_queryset.exists():
        return 0
    
    # Créer un dictionnaire pour organiser par matière
    notes_par_matiere = {}
    for note in notes_queryset:
        matiere_id = note.matiere_id
        if matiere_id not in notes_par_matiere:
            notes_par_matiere[matiere_id] = []
        notes_par_matiere[matiere_id].append(note)
    
    # Calculer les rangs pour chaque matière
    notes_a_mettre_a_jour = []
    
    for matiere_id, notes_list in notes_par_matiere.items():
        # Trier par moyenne décroissante
        notes_list.sort(key=lambda x: x.moyenne_matiere or Decimal('0'), reverse=True)
        
        # Attribuer les rangs (gérer les ex-aequo)
        current_rank = 1
        previous_note = None
        skip_counter = 0
        
        for i, note in enumerate(notes_list):
            current_note = note.moyenne_matiere
            
            if previous_note is not None and current_note == previous_note:
                # Ex-aequo : même rang
                note.rang_matiere = current_rank
                skip_counter += 1
            else:
                # Nouveau rang
                current_rank += skip_counter
                note.rang_matiere = current_rank
                skip_counter = 1
                previous_note = current_note
            
            notes_a_mettre_a_jour.append(note)
    
    # Mise à jour en masse
    if notes_a_mettre_a_jour:
        Note.objects.bulk_update(notes_a_mettre_a_jour, ['rang_matiere'])
    
    return len(notes_a_mettre_a_jour)


def precompute_rang_trimestriel(trimestre, classe):
    """
    Version optimisée pour calculer les rangs généraux
    """
    # Récupérer toutes les moyennes
    moyennes_queryset = Moyenne.objects.filter(
        periode=trimestre,
        eleve__classe_id=classe
    ).select_related('eleve')
    
    # Convertir en liste pour trier en Python
    moyennes_list = list(moyennes_queryset)
    
    # Trier par moyenne décroissante
    moyennes_list.sort(key=lambda x: x.moyenne or Decimal('0'), reverse=True)
    
    # Attribuer les rangs (gérer les ex-aequo)
    moyennes_a_mettre_a_jour = []
    current_rank = 1
    previous_moyenne = None
    skip_counter = 0
    
    for i, moyenne in enumerate(moyennes_list):
        current_moyenne = moyenne.moyenne
        
        if previous_moyenne is not None and current_moyenne == previous_moyenne:
            # Ex-aequo : même rang
            moyenne.rang = current_rank
            skip_counter += 1
        else:
            # Nouveau rang
            current_rank += skip_counter
            moyenne.rang = current_rank
            skip_counter = 1
            previous_moyenne = current_moyenne
        
        moyennes_a_mettre_a_jour.append(moyenne)
    
    # Mise à jour en masse
    if moyennes_a_mettre_a_jour:
        Moyenne.objects.bulk_update(moyennes_a_mettre_a_jour, ['rang'])
    
    return len(moyennes_a_mettre_a_jour)


def precompute_rangs(trimestre, classe):
    """
    Calcule tous les rangs (matières et général)
    """
    start = time.time()
    
    # 1. Calculer les rangs par matière
    nb_notes = precompute_rangs_matiere(trimestre, classe)
    
    # 2. Calculer les rangs généraux
    nb_moyennes = precompute_rang_trimestriel(trimestre, classe)
    
    elapsed = time.time() - start
    
    return {
        'nb_notes': nb_notes,
        'nb_moyennes': nb_moyennes,
        'temps': elapsed
    }


from django.db.models import Max, Min, Avg

def precompute_stats_classe(trimestre, classe):
    # On filtre les moyennes par la période ET par la classe de l'élève
    # Notez le double underscore 'eleve__classe_id' pour atteindre le champ dans le modèle Students
    stats = (
        Moyenne.objects
        .filter(
            periode=trimestre, 
            eleve__classe_id=classe.id  # Utilisation de l'ID pour éviter les erreurs d'instance
        )
        .aggregate(
            m_max=Max('moyenne'),
            m_min=Min('moyenne'),
            m_gen=Avg('moyenne')
        )
    )

    # Sécurité : Si stats['m_max'] est None (pas de moyennes trouvées), on met 0
    StatsClasseTrimestre.objects.update_or_create(
        classe=classe,
        trimestre=trimestre,
        defaults={
            'moyenne_max': stats['m_max'] or 0,
            'moyenne_min': stats['m_min'] or 0,
            'moyenne_generale': stats['m_gen'] or 0,
        }
    )

def precompute_moyennes_annuelles1(annee_scolaire, classe):
    # 1. On détermine si on traite une classe à trimestres ou à semestres
    # On regarde juste la première période liée à cette année pour cette classe
    premiere_note = Moyenne.objects.filter(
        periode__annee_scolaire_id=annee_scolaire,
        eleve__classe_id=classe
    ).first()

    if not premiere_note:
        return

    # On vérifie si le nom contient "Trimestre" ou "Semestre"
    is_trimestre = "Trimestre" in premiere_note.periode.periode_name
    nb_periodes_theorique = 3 if is_trimestre else 2

    # 2. Calcul
    aggregates = (
        Moyenne.objects
        .filter(
            periode__annee_scolaire_id=annee_scolaire, 
            eleve__classe_id=classe
        )
        .values('eleve_id')
        .annotate(
            total_points=Sum(F('moyenne')),
            # On divise par le nombre théorique (3 ou 2) pour être juste 
            # même si un trimestre est manquant en base de données
            moyenne_an=ExpressionWrapper(
                (Sum(F('moyenne')) * 1.0) / nb_periodes_theorique,
                output_field=DecimalField(max_digits=5, decimal_places=2)
            )
        )
    )
    
    # ... reste du code (bulk_create) identique ...

def precompute_moyennes_annuelles(annee_scolaire_id, classe_id):
    # 1. Calcul de la moyenne des moyennes trimestrielles/semestrielles
    # On filtre en suivant la relation : Moyenne -> Periode -> annee_scolaire
    aggregates = (
        Moyenne.objects
        .filter(
            periode__annee_scolaire_id=annee_scolaire_id, 
            eleve__classe_id=classe_id
        )
        .values('eleve_id')
        .annotate(
            moyenne_an=ExpressionWrapper(
                Sum(F('moyenne')) / Count(F('id')),
                output_field=DecimalField(max_digits=5, decimal_places=2)
            )
        )
    )

    # 2. Préparation des objets pour l'insertion
    annuelles_a_creer = [
        MoyenneAnnuelle(
            eleve_id=row['eleve_id'],
            annee_scolaire_id=annee_scolaire_id,
            moyenne=row['moyenne_an'] or 0
        )
        for row in aggregates
    ]

    # 3. Sauvegarde sécurisée (Suppression des anciens calculs et création)
    with transaction.atomic():
        MoyenneAnnuelle.objects.filter(
            annee_scolaire_id=annee_scolaire_id, 
            eleve__classe_id=classe_id
        ).delete()
        MoyenneAnnuelle.objects.bulk_create(annuelles_a_creer)

def precompute_rangs_annuels(annee_scolaire, classe):
    # 1. Récupérer les moyennes annuelles triées
    moyennes = list(MoyenneAnnuelle.objects.filter(
        annee_scolaire_id=annee_scolaire,
        eleve__classe_id=classe
    ).order_by('-moyenne'))

    if not moyennes:
        return

    # 2. Algorithme de calcul du rang (gère les ex-æquo)
    for i, m in enumerate(moyennes):
        if i > 0 and m.moyenne == moyennes[i-1].moyenne:
            m.rang = moyennes[i-1].rang
        else:
            m.rang = i + 1

    # 3. Sauvegarde massive
    with transaction.atomic():
        MoyenneAnnuelle.objects.bulk_update(moyennes, ['rang'])




from django.db import transaction

@transaction.atomic
def cloturer_trimestre(trimestre, classe):

    # 1️⃣ Moyennes matières + notes pondérées
    precompute_notes_trimestre(trimestre, classe)

    # 2️⃣ Rangs par matière
    precompute_rangs_matiere(trimestre, classe)

    # 3️⃣ Moyennes par catégorie
    precompute_moyennes_categorie(trimestre, classe)
    precompute_rangs_categorie(trimestre, classe)

    # 4️⃣ Moyennes générales élèves
    precompute_moyennes_eleves(trimestre, classe)

    # 5️⃣ Rang trimestriel
    precompute_rang_trimestriel(trimestre, classe)

    # 6️⃣ Stats globales de la classe 
    precompute_stats_classe(trimestre, classe)

    # 2. Si c'est la fin de l'année pour ce cycle, on calcule le bilan annuel
    if trimestre.est_cloture_annuelle:
        precompute_moyennes_annuelles(trimestre.annee_scolaire_id, classe)
        precompute_rangs_annuels(trimestre.annee_scolaire_id, classe)

    # 7️⃣ Verrouillage
    trimestre.is_complete = True
    trimestre.save()





from django.contrib import messages
from django.shortcuts import redirect
from django.http import JsonResponse
import time

# def precompute_notes_trimestre(trimestre, classe):
#     """Optimisé : Calcule les moyennes par matière pour tous les élèves"""
#     notes = Note.objects.filter(
#         trimestre=trimestre,
#         eleve__classe_id=classe
#     ).select_related('eleve', 'matiere')
    
#     notes_a_mettre_a_jour = []
    
#     for note in notes:
#         # Calcul de la moyenne
#         evaluation_classe = note.evaluation_classe or Decimal('0')
#         devoir = note.devoir or Decimal('0')
#         composition = note.composition or Decimal('0')
        
#         moyenne_note = (((evaluation_classe + devoir) / 2) + composition) / 2
#         note.moyenne_matiere = moyenne_note
#         notes_a_mettre_a_jour.append(note)
    
#     # Mise à jour en masse
#     Note.objects.bulk_update(notes_a_mettre_a_jour, ['moyenne_matiere'])

def precompute_notes_view(request):
    if request.method == 'POST':
        try:
            trimestre_id = request.POST.get('trimestre_id')
            classe_id = request.POST.get('classe_id')
            
            trimestre = Periode.objects.get(pk=trimestre_id)
            classe = Classes.objects.get(pk=classe_id)
            
            if trimestre.is_complete:
                messages.error(request, "Ce trimestre est déjà clôturé !")
                return redirect('view_note', classe_id=classe_id)
            
            start_time = time.time()
            precompute_notes_trimestre(trimestre, classe)
            elapsed_time = time.time() - start_time
            
            messages.success(
                request, 
                f"Moyennes des notes recalculées avec succès ! "
                f"({elapsed_time:.2f} secondes)"
            )
            
        except Exception as e:
            messages.error(request, f"Erreur : {str(e)}")
        
        return redirect('view_note', classe_id=classe_id)
    
    return redirect('home')

def precompute_moyennes_view(request):
    if request.method == 'POST':
        try:
            trimestre_id = request.POST.get('trimestre_id')
            classe_id = request.POST.get('classe_id')
            
            trimestre = Periode.objects.get(pk=trimestre_id)
            classe = Classes.objects.get(pk=classe_id)
            
            if trimestre.is_complete:
                messages.error(request, "Ce trimestre est déjà clôturé !")
                return redirect('view_note', classe_id=classe_id)
            
            start_time = time.time()
            precompute_moyennes_eleves(trimestre, classe)
            elapsed_time = time.time() - start_time
            
            messages.success(
                request, 
                f"Moyennes trimestrielles calculées avec succès ! "
                f"({elapsed_time:.2f} secondes)"
            )
            
        except Exception as e:
            messages.error(request, f"Erreur : {str(e)}")
        
        return redirect('view_note', classe_id=classe_id)
    
    return redirect('home')

def precompute_rangs_view(request):
    if request.method == 'POST':
        try:
            trimestre_id = request.POST.get('trimestre_id')
            classe_id = request.POST.get('classe_id')
            
            trimestre = Periode.objects.get(pk=trimestre_id)
            classe = Classes.objects.get(pk=classe_id)
            
            if trimestre.is_complete:
                messages.error(request, "Ce trimestre est déjà clôturé !")
                return redirect('view_note', classe_id=classe_id)
            
            start_time = time.time()
            precompute_rangs(trimestre, classe)
            elapsed_time = time.time() - start_time
            
            messages.success(
                request, 
                f"Tous les rangs calculés avec succès ! "
                f"({elapsed_time:.2f} secondes)"
            )
            
        except Exception as e:
            messages.error(request, f"Erreur : {str(e)}")
        
        return redirect('view_note', classe_id=classe_id)
    
    return redirect('home')

from django.utils import timezone
import time


def cloturer_trimestre_view(request):
    """Clôturer un trimestre"""
    print("=" * 50)
    print("CLOTURER_TRIMESTRE_VIEW APPELÉE !")
    print(f"Méthode: {request.method}")
    print("=" * 50)
    
    if request.method == 'POST':
        try:
            trimestre_id = request.POST.get('trimestre_id')
            classe_id = request.POST.get('classe_id')
            
            print(f"=== DEBUG: trimestre_id récupéré: {trimestre_id}")
            print(f"=== DEBUG: classe_id récupéré: {classe_id}")
            
            if not trimestre_id:
                messages.error(request, "ID du trimestre manquant!")
                return redirect('home')
                
            if not classe_id:
                messages.error(request, "ID de la classe manquant!")
                return redirect('home')
            
            trimestre = get_object_or_404(Periode, pk=trimestre_id)
            classe = get_object_or_404(Classes, pk=classe_id)
            
            if trimestre.is_complete:
                messages.error(request, "Ce trimestre est déjà clôturé !")
                return redirect('view_note', classe_id=classe_id)
            
            print(f"=== DEBUG: Début clôture pour {classe.classe_name} - {trimestre.periode_name} ===")
            
            total_start_time = time.time()
            
            # 1. Vérifier s'il y a des notes
            nb_notes = Note.objects.filter(
                trimestre=trimestre,
                eleve__classe_id=classe
            ).count()
            
            print(f"=== DEBUG: Nombre de notes à traiter: {nb_notes} ===")
            
            if nb_notes == 0:
                messages.error(request, "Aucune note à calculer !")
                return redirect('view_note', classe_id=classe_id)
            
            # 2. Calculer les moyennes par matière
            print("=== DEBUG: Étape 1 - Calcul des moyennes par matière ===")
            try:
                start = time.time()
                precompute_notes_trimestre(trimestre, classe)
                print(f"=== DEBUG: Étape 1 terminée en {time.time() - start:.2f}s ===")
            except Exception as e:
                print(f"=== DEBUG: Erreur étape 1: {e} ===")
                raise
            
            # 3. Calculer les moyennes trimestrielles
            print("=== DEBUG: Étape 2 - Calcul des moyennes trimestrielles ===")
            try:
                start = time.time()
                result_moyennes = precompute_moyennes_eleves(trimestre, classe)
                print(f"=== DEBUG: Étape 2 terminée en {time.time() - start:.2f}s ===")
            except Exception as e:
                print(f"=== DEBUG: Erreur étape 2: {e} ===")
                raise
            
            # 4. Calculer les rangs
            print("=== DEBUG: Étape 3 - Calcul des rangs ===")
            try:
                start = time.time()
                result_rangs = precompute_rangs(trimestre, classe)
                print(f"=== DEBUG: Étape 3 terminée en {time.time() - start:.2f}s ===")
            except Exception as e:
                print(f"=== DEBUG: Erreur étape 3: {e} ===")
                print("=== DEBUG: Continuation sans rangs ===")

            # 4. Calculer les rangs et Moyennes par catégorie
            print("=== DEBUG: Étape CATEGORIE ===")
            try:
                start = time.time()
                precompute_moyennes_categorie(trimestre, classe)
                precompute_rangs_categorie(trimestre, classe)
                print(f"=== DEBUG: Étape 4 terminée en {time.time() - start:.2f}s ===")
            except Exception as e:
                print(f"=== DEBUG: Erreur étape 4: {e} ===")
                print("=== DEBUG: Continuation sans precompute ===")

            # 5. Calculer les rangs et Moyennes générales élèves
            print("=== DEBUG: Étape MOYENNE TRIMESTRIELLES ===")
            try:
                start = time.time()
                precompute_moyennes_eleves(trimestre, classe)
                precompute_rang_trimestriel(trimestre, classe)
                print(f"=== DEBUG: Étape 5 terminée en {time.time() - start:.2f}s ===")
            except Exception as e:
                print(f"=== DEBUG: Erreur étape 5: {e} ===")
                print("=== DEBUG: Continuation sans Moyennes et rangs trimestriel ===")
            
            # 6. Calculer les rangs et Moyennes générales élèves
            print("=== DEBUG: Étape STATS GLOBALES ===")
            try:
                start = time.time()
                precompute_stats_classe(trimestre, classe)
                print(f"=== DEBUG: Étape 6 terminée en {time.time() - start:.2f}s ===")
            except Exception as e:
                print(f"=== DEBUG: Erreur étape 6: {e} ===")
                print("=== DEBUG: Continuation sans STATS GLOBALES ===")
            
            # 7. bilan annuel
            print("=== DEBUG: Étape bilan annuel ===")
            try:
                start = time.time()
                if trimestre.est_cloture_annuelle:
                    precompute_moyennes_annuelles(trimestre.annee_scolaire_id, classe)
                    precompute_rangs_annuels(trimestre.annee_scolaire_id, classe)
                print(f"=== DEBUG: Étape 7 terminée en {time.time() - start:.2f}s ===")
            except Exception as e:
                print(f"=== DEBUG: Erreur étape 7: {e} ===")
                print("=== DEBUG: Continuation sans bilan annuel ===")
            
            # 5. Clôturer le trimestre
            print("=== DEBUG: Étape 4 - Clôture du trimestre ===")
            try:
                trimestre.is_complete = True
                trimestre.date_cloture = timezone.now()
                trimestre.save()
                print(f"=== DEBUG: Trimestre marqué comme clôturé ===")
            except Exception as e:
                print(f"=== DEBUG: Erreur étape 4: {e} ===")
                raise
            
            total_time = time.time() - total_start_time
            print(f"=== DEBUG: Clôture terminée en {total_time:.2f}s ===")
            
            messages.success(
                request, 
                f"✅ Trimestre clôturé avec succès !\n"
                f"Temps total : {total_time:.2f} secondes\n"
                f"Nombre de notes traitées : {nb_notes}\n"
                f"Le trimestre {trimestre.periode_name} est maintenant verrouillé."
            )
            
            # Journaliser l'action
            log_action(
                user=request.user,
                action="CLÔTURE_TRIMESTRE",
                details=f"Trimestre {trimestre.periode_name} clôturé pour la classe {classe.classe_name}"
            )
            
        except Exception as e:
            print(f"=== DEBUG: Erreur globale: {e} ===")
            import traceback
            traceback.print_exc()
            
            messages.error(
                request, 
                f"❌ Erreur lors de la clôture : {str(e)}\n"
            )
        
        return redirect('view_note', classe_id=classe_id)
    
    messages.error(request, "Méthode non autorisée")
    return redirect('home')



from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.utils import timezone
import time


@transaction.atomic
def deverrouiller_trimestre_view(request):
    """Déverrouiller un trimestre clôturé"""
    if request.method == 'POST':
        try:
            trimestre_id = request.POST.get('trimestre_id')
            classe_id = request.POST.get('classe_id')
            
            if not trimestre_id or not classe_id:
                messages.error(request, "Données manquantes")
                return redirect('view_note', classe_id=classe_id)
            
            trimestre = get_object_or_404(Periode, pk=trimestre_id)
            classe = get_object_or_404(Classes, pk=classe_id)
            
            # Vérifier que le trimestre est bien clôturé
            if not trimestre.is_complete:
                messages.warning(request, "Ce trimestre n'est pas clôturé")
                return redirect('view_note', classe_id=classe_id)
            
            # Vérifier les permissions en fonction du user_type
            user = request.user
            
            # Seuls les HOD (Head of Department/Directeur) et superusers peuvent déverrouiller
            if user.user_type != '1':  # HOD
                if not user.is_superuser:
                    messages.error(request, 
                        f"Permission refusée. Seul un administrateur (HOD) peut déverrouiller un trimestre. "
                        f"Votre rôle : {user.get_user_type_display()}"
                    )
                    return redirect('view_note', classe_id=classe_id)
            
            # Vérifier si l'utilisateur HOD a les droits sur cette classe spécifique
            # Vous pouvez ajouter cette logique si vous avez une relation entre HOD et Classes
            # Par exemple : si HOD est responsable de certaines classes
            
            # Déverrouiller le trimestre
            trimestre.is_complete = False
            trimestre.date_cloture = None
            trimestre.save()
            
            # Journaliser l'action
            log_action(
                user=request.user,
                action="DÉVERROUILLEMENT_TRIMESTRE",
                details=f"Trimestre {trimestre.periode_name} déverrouillé pour la classe {classe.classe_name} par {user.get_full_name()}"
            )
            
            messages.success(
                request,
                f"✅ Trimestre {trimestre.periode_name} déverrouillé avec succès !\n"
                f"Les modifications sont à nouveau possibles."
            )
            
        except Exception as e:
            messages.error(request, f"❌ Erreur lors du déverrouillage : {str(e)}")
        
        return redirect('view_note', classe_id=classe_id)
    
    messages.error(request, "Méthode non autorisée")
    return redirect('home')


# Fonction utilitaire pour journaliser les actions
def log_action(user, action, details=""):
    """Journalise une action importante"""
    print(f"[ACTION] {user.username} - {action} - {details}")


@login_required
def selection_classe_discipline(request):
    classes = Classes.objects.all()
    trimestres = Periode.objects.filter(
        annee_scolaire=SessionYearModel.get_current_session()
    )

    return render(request, "hod_template/select_classe.html", {
        "classes": classes,
        "trimestres": trimestres
    })


from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from .models import Students, Classes, Periode, DisciplineTrimestre

def discipline_par_classe(request):
    classe_id = request.GET.get("classe_id")
    trimestre_id = request.GET.get("trimestre_id")

    classe = get_object_or_404(Classes, id=classe_id)
    trimestre = get_object_or_404(Periode, id=trimestre_id)
    annee = trimestre.annee_scolaire

    eleves = Students.objects.filter(classe_id=classe)

    if request.method == "POST":
        for eleve in eleves:
            DisciplineTrimestre.objects.update_or_create(
                eleve=eleve,
                trimestre=trimestre,
                annee_scolaire=annee,
                defaults={
                    "tableau_honneur": request.POST.get(f"tableau_{eleve.id}") == "on",
                    "felicitations": request.POST.get(f"felic_{eleve.id}") == "on",
                    "encouragements": request.POST.get(f"encour_{eleve.id}") == "on",
                    "absences": request.POST.get(f"abs_{eleve.id}") or 0,
                    "retards": request.POST.get(f"ret_{eleve.id}") or 0,
                    "avert_absences": request.POST.get(f"aver_abs_{eleve.id}") == "on",
                    "avert_retards": request.POST.get(f"aver_ret_{eleve.id}") == "on",
                    "avert_travail": request.POST.get(f"atrav_{eleve.id}") == "on",
                    "avert_discipline": request.POST.get(f"adis_{eleve.id}") == "on",
                    "blame_travail": request.POST.get(f"btrav_{eleve.id}") == "on",
                    "blame_discipline": request.POST.get(f"bdis_{eleve.id}") == "on",
                    "observation_conseil": request.POST.get(f"obs_{eleve.id}", "")
                }
            )

        messages.success(request, "Discipline enregistrée avec succès")
        return redirect(request.path + f"?classe_id={classe_id}&trimestre_id={trimestre_id}")

    disciplines = {
        d.eleve_id: d
        for d in DisciplineTrimestre.objects.filter(
            eleve__in=eleves,
            trimestre=trimestre
        )
    }

    return render(request, "hod_template/discipline_classe.html", {
        "classe": classe,
        "trimestre": trimestre,
        "eleves": eleves,
        "disciplines": disciplines
    })

#======================================= PDF ===============================================================


def generate_bulletin_pdf(request, trimestre_id, eleve_id):
    # ===============================
    # 1️⃣ Chargement des objets de base
    # ===============================
    eleve = get_object_or_404(Students, pk=eleve_id)
    trimestre = get_object_or_404(Periode, pk=trimestre_id)
    classe = eleve.classe_id
    annee_scolaire = trimestre.annee_scolaire

    # ===============================
    # DÉFINITION DES RÈGLES D'AFFICHAGE
    # ===============================
    periode_courante = trimestre.periode_name
    
    # Définir quelles périodes afficher selon la période courante
    periodes_a_afficher = []
    afficher_moyenne_annuelle = False

    # ================= TRIMESTRES =================
    if 'Trimestre' in periode_courante:
        if periode_courante == '1er Trimestre':
            pass

        elif periode_courante == '2ème Trimestre':
            periodes_a_afficher = ['1er Trimestre']

        elif periode_courante == '3ème Trimestre':
            periodes_a_afficher = ['1er Trimestre', '2ème Trimestre']
            afficher_moyenne_annuelle = True

    # ================= SEMESTRES =================
    elif 'Semestre' in periode_courante:
        if periode_courante == '1er Semestre':
            pass

        elif periode_courante == '2ème Semestre':
            periodes_a_afficher = ['1er Semestre']
            afficher_moyenne_annuelle = True


    # ===============================
    # 2️⃣ Effectif de la classe (lecture simple)
    # ===============================
    effectif_classe = Students.objects.filter(classe_id=classe).count()

    # ===============================
    # 3️⃣ Notes (déjà calculées à la clôture)
    # ===============================
    notes = (
        Note.objects
        .filter(eleve=eleve, trimestre=trimestre)
        .select_related(
            'matiere',
            'matiere__categorie',
            'matiere__professeur_id',          # Changé ici
            'matiere__professeur_id__admin'    # Changé ici
        )
        .order_by('numero_matiere')
    )

    # ===============================
    # 4️⃣ Moyennes par période (lecture seule)
    # ===============================
    moyennes_periodes_qs = (
        Moyenne.objects
        .filter(
            eleve=eleve,
            periode__annee_scolaire=annee_scolaire
        )
        .select_related('periode')
    )

    moyennes_par_periode = {
        m.periode.periode_name: {
            "moyenne": m.moyenne,
            "rang": m.rang,
        }
        for m in moyennes_periodes_qs.only(
            "moyenne", "rang", "periode__periode_name"
        )
    }


    # ===============================
    # 5️⃣ Moyenne trimestrielle + rang
    # ===============================
    moyenne_trimestre_obj = (
        Moyenne.objects
        .filter(eleve=eleve, periode=trimestre)
        .only('moyenne', 'rang')
        .first()
    )

    moyenne_trimestre = moyenne_trimestre_obj.moyenne if moyenne_trimestre_obj else None
    rang_trimestre = moyenne_trimestre_obj.rang if moyenne_trimestre_obj else None

    # ===============================
    # 6️⃣ Moyennes par catégorie (déjà pré-calculées)
    # ===============================
    moyennes_par_categorie = (
        MoyenneCategorie.objects
        .filter(eleve=eleve, periode=trimestre)
        .select_related('categorie')
    )

    # ===============================
    # 7️⃣ Statistiques de la classe (OPTION 1 – rapide)
    # ===============================
    stats_classe = (
        StatsClasseTrimestre.objects
        .filter(classe=classe, trimestre=trimestre)
        .only('moyenne_max', 'moyenne_min', 'moyenne_generale')
        .first()
    )

    discipline = DisciplineTrimestre.objects.filter(
        eleve=eleve,
        trimestre=trimestre,
        annee_scolaire=annee_scolaire
    ).first()


    moyenne_max = stats_classe.moyenne_max if stats_classe else None
    moyenne_min = stats_classe.moyenne_min if stats_classe else None
    moyenne_generale = stats_classe.moyenne_generale if stats_classe else None


    totaux = notes.aggregate(
        total_coefficients=Sum('coefficient'),
        total_pondered=Sum('note_ponderee')
    )

    # Utiliser .first() pour obtenir directement l'objet ou None s'il n'existe pas
    moyenne_annuelle = MoyenneAnnuelle.objects.filter(
        eleve=eleve, 
        annee_scolaire=annee_scolaire
    ).first()

    if moyenne_annuelle:
        print(f"Moyenne: {moyenne_annuelle.moyenne}, Rang: {moyenne_annuelle.rang}")


    
    # Créer un objet BytesIO pour stocker le PDF
    buffer = BytesIO()
    
    # Créer un canvas PDF
    c = canvas.Canvas(buffer, pagesize=letter)
    c = my_temp(c)

    c.setStrokeColorRGB(0.1,0.8,0.1)
    c.setFillColorRGB(0,0,0)

    
    c.setFont("Helvetica-Bold", 18)
    c.drawString(35, 8.1*inch, f"BULLETIN DE NOTES DU {trimestre.periode_name}")
    
    c.setFont("Helvetica-Bold", 13)
    c.drawString(0, 7.8*inch, "Nom : " + eleve.admin.first_name) 
    c.drawString(0, 7.5*inch, "Prénom : " + eleve.admin.last_name)
    # c.drawString(0, 7.2*inch, "Sexe : " + eleve.gender)
    # c.drawString(80, 7.2*inch, "Statut : " + eleve.statut)
    # c.drawString(200, 7.2*inch, "N° Matricule : " + eleve.numero_matricule)
    # c.drawString(0, 6.9*inch, "Date de Naissance: " + eleve.date_naissance.strftime('%d-%b-%Y'))
    
    c.setFont("Helvetica-Bold", 12)
    c.drawString(4.8*inch, 9.0*inch, 'Année Scolaire: ' + f" {annee_scolaire}")
    table_classe = [
        ["CLASSE", "EFFECTIF"],
        [classe.classe_name, str(effectif_classe)],
        
    ]
    

    # Dessiner le tableau
    table = Table(table_classe, colWidths=[100, 60], rowHeights=14)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.gray),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTSIZE', (0, 0), (-1, -1), 12)
    ]))

    table.wrapOn(c, 4.8*inch, 8.5*inch,)
    table.drawOn(c, 4.8*inch, 8.5*inch,)

    #c.drawString(4.8*inch, 9.0*inch, 'Année Scolaire: ' + f" {annee_scolaire}")
    table_sexe_status = [
        ["SEXE", "STATUT"],
        [eleve.gender, eleve.statut],
        
    ]

     # Dessiner le tableau
    table = Table(table_sexe_status, colWidths=[100, 60], rowHeights=14)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.gray),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTSIZE', (0, 0), (-1, -1), 12)
    ]))

    table.wrapOn(c, 4.8*inch, 7.6*inch,)
    table.drawOn(c, 4.8*inch, 7.6*inch,)

    table_matricule = [
        [f"N° Matricule: {eleve.numero_matricule}"],
        
    ]

     # Dessiner le tableau
    table = Table(table_matricule, colWidths=[160, 0], rowHeights=14)
    table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTSIZE', (0, 0), (-1, -1), 12)
    ]))

    table.wrapOn(c, 4.8*inch, 7.4*inch,)
    table.drawOn(c, 4.8*inch, 7.4*inch,)

    table_date_naissance = [
        [f"Date de Nais: {eleve.date_naissance.strftime('%d-%b-%Y')}"]
        
    ]

     # Dessiner le tableau
    table = Table(table_date_naissance, colWidths=[160, 0], rowHeights=14)
    table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTSIZE', (0, 0), (-1, -1), 12)
    ]))

    table.wrapOn(c, 4.8*inch, 7.2*inch,)
    table.drawOn(c, 4.8*inch, 7.2*inch,)
    
    


    col_widths = [90, 50, 50, 50, 50, 30, 50,40,100, 80]

    # Convertir le HTML en tableau pour l'ajouter au PDF

    # Correction de l'accès au dictionnaire
    totals_row = [
        [
            'Totaux :', '', '', '', '', 
            f"{totaux['total_coefficients']}", 
            f"{totaux['total_pondered']:.2f}"
        ] + [''] * 2 
    ]

    eps_note = notes.filter(matiere__matiere_name='EPS').first()

    # Préparer les données pour le tableau des notes
    data = [['Matières', 'Notes de\n classe', 'Devoir', 'Compo', 'Moy', 'Coef', 'Notes', 'Rang', 'Observations', 'Prof chargé']]

    for note in notes:
        data.append([
            note.matiere.matiere_name, 
            'Inapte' if note.matiere.matiere_name=='EPS' and eleve.aptitude_sport=='Inapte' else note.evaluation_classe, 
            'Inapte' if note.matiere.matiere_name=='EPS' and eleve.aptitude_sport=='Inapte' else note.devoir, 
            'Inapte' if note.matiere.matiere_name=='EPS' and eleve.aptitude_sport=='Inapte' else note.composition, 
            '  ' if note.matiere.matiere_name=='EPS' and eleve.aptitude_sport=='Inapte' else "{:.2f}".format(note.moyenne_matiere),  # Formatage de la moyenne avec deux chiffres après la virgule
            note.coefficient, 
            "{:.2f}".format(note.note_ponderee) if note.note_ponderee is not None else ' ',  # Formatage de la moyenne pondérée avec deux chiffres après la virgule
            '  ' if note.matiere.matiere_name=='EPS' and eleve.aptitude_sport=='Inapte' else f"{note.rang_matiere}{'er' if note.rang_matiere == 1 and eleve.gender == 'M' else 'ère' if note.rang_matiere == 1 and eleve.gender == 'F' else 'ème'}", 
            'INAPTE' if note.matiere.matiere_name=='EPS' and eleve.aptitude_sport=='Inapte' else 'TRÈS FAIBLE' if note.moyenne_matiere < 5 else 
            'FAIBLE' if 5 <= note.moyenne_matiere < 7 else 
            'TRÈS INSUFFISANT' if 7 <= note.moyenne_matiere < 8 else 
            'INSUFFISANT' if 8 <= note.moyenne_matiere < 10 else 
            'PASSABLE' if 10 <= note.moyenne_matiere < 12 else 
            'ASSEZ BIEN' if 12 <= note.moyenne_matiere < 14 else 
            'BIEN' if 14 <= note.moyenne_matiere < 16 else 
            'TRÈS BIEN' if 16 <= note.moyenne_matiere < 18 else 
            'EXCELLENT' , 
            note.matiere.professeur_id.admin.first_name
        ])
    
    if not eps_note and eleve.aptitude_sport == 'Inapte':
        eps_matiere = Matieres.objects.filter(matiere_name='EPS').select_related(
            'professeur_id__admin'
        ).first()

        if eps_matiere:
            data.append([
                'EPS',
                'Inapte',
                'Inapte',
                'Inapte',
                ' ',
                eps_matiere.coefficient,
                ' ',
                ' ',
                'DISPENSE',
                eps_matiere.professeur_id.admin.first_name
            ])


    data.extend(totals_row)
    # Créer le tableau
    table = Table(data, colWidths=col_widths, rowHeights=None)
    # Appliquer un style au tableau
    style = TableStyle([('BACKGROUND', (0, 0), (-1, 0), colors.gray),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                        ('GRID', (0, 0), (-1, -1), 1, colors.black)])

    # Appliquer le style à la ligne des totaux 
    total_row_index = len(data) - 1 
    style.add('FONTNAME', (0, total_row_index), (-1, total_row_index), 'Helvetica-Bold') 
    style.add('FONTSIZE', (0, total_row_index), (-1, total_row_index), 13)

    table.setStyle(style)

    # Positionner le tableau sur le canevas
    table.wrapOn(c, 0, 0)
    table.drawOn(c, -60, 250)
    
    c.drawString(-0.4 * inch, 2.8 * inch, f"Moyenne Générale du {trimestre.periode_name} : {moyenne_trimestre:.2f}")
    c.drawString(-0.4 * inch, 2.5 * inch, f"Rang : {rang_trimestre}{'er' if rang_trimestre == 1 and eleve.gender == 'M' else 'ère' if rang_trimestre == 1 and eleve.gender == 'F' else 'ème'}")
    
    y_position = 2.75 * inch
    c.setFont("Helvetica-Bold", 9)
    y_position -= 0.5 * inch

    # Afficher les périodes selon les règles définies
    for periode_name in periodes_a_afficher:
        data = moyennes_par_periode.get(periode_name)

        if data and data["moyenne"] is not None:
            suffixe = get_rang_suffix(data["rang"], eleve.gender)

            c.drawString(
                1.0 * inch,
                y_position,
                f"Moyenne du {periode_name} : {data['moyenne']:.2f}   Rang : {suffixe}"
            )
            y_position -= 0.2 * inch

    
    # Afficher la moyenne annuelle si nécessaire
    if afficher_moyenne_annuelle and moyenne_annuelle is not None:
        c.setFont("Helvetica-Bold", 12)
        suffixe = 'er' if moyenne_annuelle.rang == 1 and eleve.gender == 'M' else 'ère' if moyenne_annuelle.rang == 1 and eleve.gender == 'F' else 'ème'
        
        c.drawString(1.0 * inch, y_position, 
                f"Moyenne Annuelle : {moyenne_annuelle.moyenne:.2f}") 
        c.drawString(1.0 * inch, y_position-0.2 * inch, 
                f"Rang Annuel : {moyenne_annuelle.rang}{suffixe}") 
        
    # Utilisez "ou 0" pour éviter le NoneType lors du formatage
    c.drawString(4.2 * inch, 1.3 * inch, f"Moyenne Générale de la classe : {moyenne_generale or 0:.2f}")
    c.drawString(4.2 * inch, 1.7 * inch, f"Forte Moyenne de la classe : {moyenne_max or 0:.2f}")
    c.drawString(4.2 * inch, 1.5 * inch, f"Faible Moyenne de la classe : {moyenne_min or 0:.2f}")
    

    table_classe = [["Catégories Matières", "Moyenne", "Rang"]]

    for mc in moyennes_par_categorie:
        table_classe.append([
            mc.categorie.nom, 
            "{:.2f}".format(mc.moyenne) if mc.moyenne else "0.00",
            get_rang_suffix(mc.rang, eleve.gender),
        ])

    # Dessiner le tableau
    table = Table(table_classe, colWidths=[120, 60, 50], rowHeights=14)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.gray),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTSIZE', (0, 0), (-1, -1), 12)
    ]))
    
    table.wrapOn(c, 4.2 * inch, 2.0 * inch)
    table.drawOn(c, 4.2 * inch, 2.0 * inch)

    
    c.setFont("Helvetica-Bold", 14)

    c.drawString(1.8 * inch, 0.5 * inch, "Observations du conseil")
    c.drawString(1.8 * inch, 0.3 * inch, "______________________")
    c.drawString(1.8 * inch, 0.0 * inch, "______________________")

    c.setFont("Helvetica-Bold", 12)
    import locale
    from datetime import date

    #locale.setlocale(locale.LC_TIME, 'fr_FR.UTF-8')

    # Obtenir la date d'aujourd'hui
    dt = date.today().strftime("%d-%b-%Y")

    c.drawString(4.8 * inch, 1 * inch, "BLITTA, le " + dt)

    c.setFont("Helvetica-Oblique", 12)
    c.drawString(5.3 * inch, 0.6 * inch, "Le Proviseur")
    

    # Tableau de disciplines et d'observations
    table_disciplines = [
        ["TABLEAU D'HONNEUR", "✔" if discipline and discipline.tableau_honneur else ""],
        ["FELICITATIONS", "✔" if discipline and discipline.felicitations else ""],
        ["ENCOURAGEMENTS", "✔" if discipline and discipline.encouragements else ""],
    ]


    # Dessiner le tableau
    table = Table(table_disciplines, colWidths=[114, 40], rowHeights=14)
    table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTSIZE', (0, 0), (-1, -1), 10)
    ]))

    table.wrapOn(c, 1.2 * inch, 0.85 * inch)
    table.drawOn(c, 1.2 * inch, 0.85 * inch)

    # Les sections AVERTISSEMENT et BLAME (sans données)
    # Créer des tables vides pour ces sections

    absences_and_retard_table = [
        ["Absences", f"{discipline.absences} h" if discipline and discipline.absences else ""],
        ["Retard", f"{discipline.retards} h" if discipline and discipline.retards else ""],
    ]

    empty_table_avertissement = [
        ["Absences", "✔" if discipline and discipline.avert_absences else ""],
        ["Retards", "✔" if discipline and discipline.avert_retards else ""],
        ["Travail", "✔" if discipline and discipline.avert_travail else ""],
        ["Discipline", "✔" if discipline and discipline.avert_discipline else ""],
    ]


    empty_table_blame = [
        ["Travail", "✔" if discipline and discipline.blame_travail else ""],
        ["Discipline", "✔" if discipline and discipline.blame_discipline else ""],
    ]

    # Tableau pour ABSENCE ET RETARD
    absence_table = Table(absences_and_retard_table, colWidths=[60, 30], rowHeights=14)
    absence_table.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTSIZE', (0, 0), (-1, -1), 10)
    ]))
    absence_table.wrapOn(c, -0.4 * inch, 1.8 * inch)
    absence_table.drawOn(c, -0.4 * inch, 1.8 * inch)

    # Tableau pour AVERTISSEMENT
    avertissement_table = Table(empty_table_avertissement, colWidths=[60, 30], rowHeights=14)
    avertissement_table.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTSIZE', (0, 0), (-1, -1), 10)
    ]))
    avertissement_table.wrapOn(c, -0.4 * inch, 0.6 * inch)
    avertissement_table.drawOn(c, -0.4 * inch, 0.6 * inch)

    # Tableau pour BLAME
    blame_table = Table(empty_table_blame, colWidths=[60, 30], rowHeights=14)
    blame_table.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTSIZE', (0, 0), (-1, -1), 10)
    ]))
    blame_table.wrapOn(c, -0.4 * inch, 0.0 * inch)
    blame_table.drawOn(c, -0.4 * inch, 0.0 * inch)

    c.setFont("Helvetica-Bold", 8)
    c.drawString(-0.2*inch, 1.45*inch, "AVERTISSEMENT")

    c.setFont("Helvetica-Bold", 8)
    c.drawString(0*inch, 0.4*inch, "BLAME")

    c.setFont("Helvetica-Bold", 12)
    c.drawString(0*inch, -0.2*inch, "Titulaire")

    c.setFont("Helvetica-Bold", 12)
    c.drawString(0*inch, -0.8*inch, classe.titulaire.admin.first_name + "  "+ classe.titulaire.admin.last_name )

    c.showPage()
    c.save()

    # Récupérer le contenu du buffer
    pdf = buffer.getvalue()
    buffer.close()

    # Retourner le PDF en tant que réponse HTTP pour le téléchargement ou l'affichage
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{eleve.admin.first_name}_{eleve.admin.last_name}.pdf"'
    response.write(pdf)
    return response


def get_rang_suffix(rang, gender):
    if not rang: return "---"
    if rang == 1:
        return f"{rang}er" if gender == 'M' else f"{rang}ère"
    return f"{rang}ème"


from io import BytesIO
from PyPDF2 import PdfReader, PdfWriter
import zipfile

@staticmethod
def download_class_reports(request, trimestre_id, classe_id):
    # Récupérer la classe et le trimestre
    trimestre = get_object_or_404(Periode, pk=trimestre_id)
    classe = Classes.objects.get(pk=classe_id)
    annee_scolaire = trimestre.annee_scolaire
    
    # FILTRER les élèves : seulement ceux inscrits dans l'année scolaire du trimestre
    eleves = classe.students.filter(annee_scolaire=annee_scolaire)
    
    # Vérification supplémentaire
    if not eleves.exists():
        return HttpResponse("Aucun élève trouvé pour cette classe et cette année scolaire")

    # Créer un objet PdfWriter pour fusionner les PDFs
    pdf_writer = PdfWriter()
    
    for eleve in eleves:
        try:
            # Générer le bulletin pour chaque élève
            eleve_report = generate_bulletin_pdf(request, trimestre.id, eleve.id)
            
            # Lire le PDF généré avec PyPDF2
            pdf_reader = PdfReader(BytesIO(eleve_report.content))
            
            # Ajouter toutes les pages du PDF élève au PDF fusionné
            for page_num in range(len(pdf_reader.pages)):
                page = pdf_reader.pages[page_num]
                pdf_writer.add_page(page)
                
        except Exception as e:
            print(f"Erreur pour l'élève {eleve.admin.first_name} {eleve.admin.last_name}: {e}")
            continue

    # Créer un buffer pour le PDF fusionné
    merged_pdf_buffer = BytesIO()
    pdf_writer.write(merged_pdf_buffer)
    merged_pdf_buffer.seek(0)

    # Créer une réponse HTTP avec le PDF fusionné
    response = HttpResponse(merged_pdf_buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{classe.classe_name}_reports_merged.pdf"'

    return response



@staticmethod
def download_class_reports3(request, trimestre_id, classe_id):
    # Récupérer la classe et le trimestre
    trimestre = get_object_or_404(Periode, pk=trimestre_id)
    classe = Classes.objects.get(pk=classe_id)
    annee_scolaire = trimestre.annee_scolaire
    
    # FILTRER les élèves : seulement ceux inscrits dans l'année scolaire du trimestre
    eleves = classe.students.filter(annee_scolaire=annee_scolaire)
    
    # Vérification supplémentaire
    if not eleves.exists():
        return HttpResponse("Aucun élève trouvé pour cette classe et cette année scolaire")

    # Créer un objet BytesIO pour stocker l'archive ZIP
    zip_buffer = BytesIO()

    # Créer l'archive ZIP
    with zipfile.ZipFile(zip_buffer, 'a', zipfile.ZIP_DEFLATED) as report_zip:
        for eleve in eleves:
            try:
                # Générer le bulletin pour chaque élève
                eleve_report = generate_bulletin_pdf(request, trimestre.id, eleve.id)
                
                # Ajouter le bulletin à l'archive
                report_zip.writestr(f"{eleve.admin.first_name}_{eleve.admin.last_name}.pdf", eleve_report.content)
                
            except Exception as e:
                print(f"Erreur pour l'élève {eleve.admin.first_name} {eleve.admin.last_name}: {e}")
                continue  # Continuer avec les autres élèves même si un échoue

    # Finaliser l'archive ZIP
    zip_buffer.seek(0)

    # Créer une réponse HTTP avec l'archive ZIP
    response = HttpResponse(zip_buffer, content_type='application/zip')
    response['Content-Disposition'] = f'attachment; filename="{classe.classe_name}_reports.zip"'

    return response




@staticmethod
def download_class_reports1(request, trimestre_id, classe_id):
    trimestre = get_object_or_404(Periode, pk=trimestre_id)
    classe = get_object_or_404(Classes, pk=classe_id)
    
    # 1. Charger tous les élèves avec leurs données d'admin en une seule requête
    eleves = Students.objects.filter(
        classe_id=classe, 
        annee_scolaire=trimestre.annee_scolaire
    ).select_related('admin')

    # 2. Pré-calculer les stats globales de la classe (Une seule fois !)
    stats_classe = StatsClasseTrimestre.objects.filter(
        classe=classe, trimestre=trimestre
    ).first()
    effectif_classe = eleves.count()

    zip_buffer = BytesIO()
    with zipfile.ZipFile(zip_buffer, 'w') as report_zip:
        for eleve in eleves:
            # On passe les stats déjà chargées à la fonction de génération
            pdf_content = generate_single_pdf_content(eleve, trimestre, stats_classe, effectif_classe)
            
            filename = f"{eleve.admin.last_name}_{eleve.admin.first_name}.pdf".replace(" ", "_")
            report_zip.writestr(filename, pdf_content)

    zip_buffer.seek(0)
    response = HttpResponse(zip_buffer, content_type='application/zip')
    response['Content-Disposition'] = f'attachment; filename="Bulletins_{classe.classe_name}.zip"'
    return response

#======================================
def generate_bulletin_pdf1(request, trimestre_id, eleve_id):
    eleve = get_object_or_404(Students, pk=eleve_id)
    trimestre = get_object_or_404(Periode, pk=trimestre_id)
    annee_scolaire = trimestre.annee_scolaire
    classe = eleve.classe_id
    
    classes_info = Classes.objects.annotate(nombre_eleves=Count('students')).select_related('titulaire__admin')
    # Trouver les informations de la classe de l'élève dans le résultat annoté
    classe_annotated_info = classes_info.filter(id=classe.id).first()

    if classe_annotated_info:
        effectif_classe = classe_annotated_info.nombre_eleves
    else:
        print("Classe non trouvée ou aucun effectif annoté pour cette classe")


    # Ajouter les notes
    notes = Note.objects.filter(eleve=eleve, trimestre=trimestre).order_by('numero_matiere')
    for note in notes:
        # Calculez la moyenne_note pour chaque note
        note.moyenne_matiere = (((note.evaluation_classe + note.devoir)/2) + note.composition) / 2
        note.moyenne_ponderee = note.moyenne_note * note.coefficient
        
         # Mettre à jour le rang_matiere à partir de la table RangMatiere
        rang_matiere_obj = RangMatiere.objects.filter(
            eleve=eleve,
            matiere=note.matiere,
            periode=trimestre
        ).first()

        if rang_matiere_obj:
            note.rang_matiere = rang_matiere_obj.rang
            note.save()

    # Vérifier si l'élève est inapte au sport
    if eleve.aptitude_sport == 'Inapte':
        total_coefficients = sum(note.coefficient for note in notes if note.matiere.matiere_name != 'EPS')
        total_pondered = sum(note.moyenne_ponderee for note in notes if note.matiere.matiere_name != 'EPS' and note.moyenne_ponderee is not None)
    else:
        total_coefficients = sum(note.coefficient for note in notes)
        total_pondered = sum(note.moyenne_ponderee if note.moyenne_ponderee is not None else Decimal(0) for note in notes)

    # Calculer la moyenne trimestrielle
    moyenne_trimestrielle = total_pondered / total_coefficients if total_coefficients > 0 else 0

    
    moyennes_par_categorie = {}
    for note in notes:
        categorie = note.matiere.categorie.nom
        if categorie not in moyennes_par_categorie:
            moyennes_par_categorie[categorie] = note.calculer_moyenne_categorie()
            
        # Dictionnaire pour stocker les notes par catégorie
    notes_par_categorie = {}

    # Grouper les notes par catégorie de matière
    for note in notes:
        categorie = note.matiere.categorie.nom
        if categorie not in notes_par_categorie:
            notes_par_categorie[categorie] = []
        notes_par_categorie[categorie].append(note)

    
    moyennes_classe = Moyenne.objects.filter(eleve__classe_id=classe, periode=trimestre)
    moyenne_max = moyennes_classe.aggregate(Max('moyenne'))['moyenne__max']
    moyenne_min = moyennes_classe.aggregate(Min('moyenne'))['moyenne__min']
    moyenne_generale = moyennes_classe.aggregate(Avg('moyenne'))['moyenne__avg']
    
    moyenne_trimestre_obj = Moyenne.objects.get(eleve=eleve, periode=trimestre)
    moyenne_trimestre = moyenne_trimestre_obj.moyenne if moyenne_trimestre_obj else None
    rang_trimestre = moyenne_trimestre_obj.rang if moyenne_trimestre_obj else None

    
    
    # Créer un objet BytesIO pour stocker le PDF
    buffer = BytesIO()
    
    # Créer un canvas PDF
    c = canvas.Canvas(buffer, pagesize=letter)
    c = my_temp(c)

    c.setStrokeColorRGB(0.1,0.8,0.1)
    c.setFillColorRGB(0,0,0)

    
    c.setFont("Helvetica-Bold", 18)
    c.drawString(35, 8.1*inch, f"BULLETIN DE NOTES DU {trimestre.periode_name}")
    
    c.setFont("Helvetica-Bold", 13)
    c.drawString(0, 7.8*inch, "Nom : " + eleve.admin.first_name) 
    c.drawString(0, 7.5*inch, "Prénom : " + eleve.admin.last_name)
    c.drawString(0, 7.2*inch, "Sexe : " + eleve.gender)
    c.drawString(80, 7.2*inch, "Statut : " + eleve.statut)
    c.drawString(200, 7.2*inch, "N° Matricule : " + eleve.numero_matricule)
    c.drawString(0, 6.9*inch, "Date de Naissance: " + eleve.date_naissance.strftime('%d-%b-%Y'))
    
    c.setFont("Helvetica-Bold", 12)
    c.drawString(4.8*inch, 9.0*inch, 'Année Scolaire: ' + f" {annee_scolaire}")
    table_classe = [
        ["CLASSE", "EFFECTIF"],
        [classe.classe_name, str(effectif_classe)],
        
    ]

    # Dessiner le tableau
    table = Table(table_classe, colWidths=[100, 60], rowHeights=14)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.gray),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTSIZE', (0, 0), (-1, -1), 12)
    ]))

    table.wrapOn(c, 4.8*inch, 8.5*inch,)
    table.drawOn(c, 4.8*inch, 8.5*inch,)
    
    # Récupérer le chemin de l'image de profil de l'élève
    image_path = settings.BASE_DIR / eleve.profile_pic.name
    # Vérifier si le fichier existe
    if not os.path.exists(image_path):
        raise OSError(f"Cannot open resource: {image_path}")
    
    if image_path:
        # Dessiner l'image sur le PDF
        c.drawImage(image_path, 5.5 * inch, 6.8 * inch, width=100, height=120)
    else:
        print("Image non trouvée")
    

    col_widths = [90, 50, 50, 50, 50, 30, 50,40,100, 80]

    # Convertir le HTML en tableau pour l'ajouter au PDF
    for categorie, notes in notes_par_categorie.items():
        totals_row = [
        ['Totaux :', '', '', '', '', f'{total_coefficients}', f'{"{:.2f}".format(total_pondered)}']
        + [''] * 2  # Ajouter des colonnes vides pour compenser
        ]
        # Préparer les données pour le tableau des notes
        data = [['Catégorie', 'Matières', 'Notes de\n classe', 'Devoir', 'Compo', 'Moy', 'Coef', 'Notes', 'Rang', 'Observations', 'Prof chargé']]

        
        # Ajouter une ligne pour la catégorie
        data.append([categorie] + [''] * 10)
        
        for note in notes:
            data.append([
                '',  # Catégorie vide pour les lignes suivantes
                note.matiere.matiere_name, 
                'Inapte' if note.matiere.matiere_name == 'EPS' and eleve.aptitude_sport == 'Inapte' else note.evaluation_classe, 
                'Inapte' if note.matiere.matiere_name == 'EPS' and eleve.aptitude_sport == 'Inapte' else note.devoir, 
                'Inapte' if note.matiere.matiere_name == 'EPS' and eleve.aptitude_sport == 'Inapte' else note.composition, 
                '  ' if note.matiere.matiere_name == 'EPS' and eleve.aptitude_sport == 'Inapte' else "{:.2f}".format(note.moyenne_note),
                note.coefficient, 
                "{:.2f}".format(note.moyenne_ponderee) if note.moyenne_ponderee is not None else ' ',  
                '  ' if note.matiere.matiere_name == 'EPS' and eleve.aptitude_sport == 'Inapte' else f"{note.rang_matiere}{'er' if note.rang_matiere == 1 and eleve.gender == 'M' else 'ère' if note.rang_matiere == 1 and eleve.gender == 'F' else 'ème'}", 
                'INAPTE' if note.matiere.matiere_name == 'EPS' and eleve.aptitude_sport == 'Inapte' else 'TRÈS FAIBLE' if note.moyenne_note < 5 else 
                'FAIBLE' if 5 <= note.moyenne_note < 7 else 
                'TRÈS INSUFFISANT' if 7 <= note.moyenne_note < 8 else 
                'INSUFFISANT' if 8 <= note.moyenne_note < 10 else 
                'PASSABLE' if 10 <= note.moyenne_note < 12 else 
                'ASSEZ BIEN' if 12 <= note.moyenne_note < 14 else 
                'BIEN' if 14 <= note.moyenne_note < 16 else 
                'TRÈS BIEN' if 16 <= note.moyenne_note < 18 else 
                'EXCELLENT' , 
                note.matiere.professeur_id.admin.first_name
            ])

    data.extend(totals_row)

    # Créer le tableau
    table = Table(data, colWidths=col_widths, rowHeights=None)
    # Appliquer un style au tableau
    style = TableStyle([('BACKGROUND', (0, 0), (-1, 0), colors.gray),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                        ('GRID', (0, 0), (-1, -1), 1, colors.black)])

    table.setStyle(style)

    # Positionner le tableau sur le canevas
    table.wrapOn(c, 0, 0)
    table.drawOn(c, -60, 270)
    
    table_classe = [
        ["Catégorie Matière", "Moyenne"],
        
        
    ] 
    for categorie, moyenne in moyennes_par_categorie.items():
        table_classe.append([
            categorie,
            "{:.2f}".format(moyenne),
        ])

    # Dessiner le tableau
    table = Table(table_classe, colWidths=[200, 60], rowHeights=14)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.gray),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTSIZE', (0, 0), (-1, -1), 12)
    ]))
    
    table.wrapOn(c, -0.4 * inch, 3.3 * inch)
    table.drawOn(c, -0.4 * inch, 2.5 * inch)

    
    c.setFont("Helvetica-Bold", 14)

    c.drawString(1.8 * inch, 1 * inch, "Observations du conseil")
    c.drawString(1.8 * inch, 0.8 * inch, "______________________")
    c.drawString(1.8 * inch, 0.5 * inch, "______________________")

    c.setFont("Helvetica-Bold", 12)
    import locale
    from datetime import date

    #locale.setlocale(locale.LC_TIME, 'fr_FR.UTF-8')

    # Obtenir la date d'aujourd'hui
    dt = date.today().strftime("%d-%b-%Y")

    c.drawString(4.8 * inch, 1 * inch, "BLITTA, le " + dt)

    c.setFont("Helvetica-Oblique", 12)
    c.drawString(5.3 * inch, 0.6 * inch, "Le Proviseur")
    

    # Tableau de disciplines et d'observations
    # table_disciplines = [
    #     ["FELICITATIONS", ""],
    #     ["ENCOURAGEMENTS", ""],
    #     ["TABLEAU D'HONNEUR", ""]
    # ]

    # # Dessiner le tableau
    # table = Table(table_disciplines, colWidths=[114, 40], rowHeights=14)
    # table.setStyle(TableStyle([
    #     ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
    #     ('GRID', (0, 0), (-1, -1), 1, colors.black),
    #     ('FONTSIZE', (0, 0), (-1, -1), 8)
    # ]))

    # table.wrapOn(c, -0.4 * inch, 2.3 * inch)
    # table.drawOn(c, -0.4 * inch, 2.3 * inch)

    # Les sections AVERTISSEMENT et BLAME (sans données)
    # Créer des tables vides pour ces sections

    empty_table_avertissement = [
        ["Absences", ""],
        ["Retards", ""],
        ["Travail", ""],
        ["Discipline", ""],
        ["Exclusions", ""],
    ]

    empty_table_blame = [
        ["Travail", ""],
        ["Discipline", ""],
    ]

    # Tableau pour AVERTISSEMENT
    avertissement_table = Table(empty_table_avertissement, colWidths=[80, 50], rowHeights=14)
    avertissement_table.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTSIZE', (0, 0), (-1, -1), 10)
    ]))
    avertissement_table.wrapOn(c, -0.4 * inch, 1.1 * inch)
    avertissement_table.drawOn(c, -0.4 * inch, 1.1 * inch)

    # Tableau pour BLAME
    blame_table = Table(empty_table_blame, colWidths=[80, 50], rowHeights=13)
    blame_table.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTSIZE', (0, 0), (-1, -1), 10)
    ]))
    blame_table.wrapOn(c, -0.4 * inch, 0.5 * inch)
    blame_table.drawOn(c, -0.4 * inch, 0.5 * inch)

    c.setFont("Helvetica-Bold", 9)
    c.drawString(0*inch, 2.15*inch, "AVERTISSEMENT")

    c.setFont("Helvetica-Bold", 9)
    c.drawString(0*inch, 0.95*inch, "BLAME")

    c.setFont("Helvetica-Bold", 12)
    c.drawString(0*inch, 0.3*inch, "Titulaire")

    c.setFont("Helvetica-Bold", 12)
    c.drawString(0*inch, -0.3*inch, classe.titulaire.admin.first_name + "  "+ classe.titulaire.admin.last_name )

    c.showPage()
    c.save()

    # Récupérer le contenu du buffer
    pdf = buffer.getvalue()
    buffer.close()

    # Retourner le PDF en tant que réponse HTTP pour le téléchargement ou l'affichage
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{eleve.admin.first_name}_{eleve.admin.last_name}.pdf"'
    response.write(pdf)
    return response

def generate_bulletin_pdf2(request, trimestre_id, eleve_id):
    eleve = get_object_or_404(Students, pk=eleve_id)
    trimestre = get_object_or_404(Periode, pk=trimestre_id)
    annee_scolaire = trimestre.annee_scolaire
    classe = eleve.classe_id
    
    # Obtenir toutes les périodes de l'année scolaire
    periodes = Periode.objects.filter(annee_scolaire=annee_scolaire).order_by('periode_name')

    
    classes_info = Classes.objects.annotate(nombre_eleves=Count('students')).select_related('titulaire__admin')
    # Trouver les informations de la classe de l'élève dans le résultat annoté
    classe_annotated_info = classes_info.filter(id=classe.id).first()

    if classe_annotated_info:
        effectif_classe = classe_annotated_info.nombre_eleves
    else:
        print("Classe non trouvée ou aucun effectif annoté pour cette classe")


    

    # Obtenir les notes et annoter les champs calculés
    notes = Note.objects.filter(eleve=eleve, trimestre=trimestre).annotate(
        moyenne_note=ExpressionWrapper(
            (((F('evaluation_classe') + F('devoir')) / 2) + F('composition')) / 2,
            output_field=DecimalField()
        ),
        moyenne_ponderee=ExpressionWrapper(
            (((F('evaluation_classe') + F('devoir')) / 2) + F('composition')) / 2 * F('coefficient'),
            output_field=DecimalField()
        )
    ).order_by('numero_matiere')

    # Mettre à jour le rang_matiere
    RangMatiere.objects.filter(
        eleve=eleve,
        matiere__in=notes.values('matiere'),
        periode=trimestre
    ).update(
        rang=Case(
            When(eleve=eleve, then=F('rang')),
            output_field=IntegerField()
        )
    )

    # Calculer les moyennes par période
    moyennes_par_periode = {}
    toutes_periodes_avant = True

    for periode in periodes:
        notes_pour_periode = notes.filter(trimestre=periode)
        if notes_pour_periode.exists():
            total_coefficients = notes_pour_periode.aggregate(total_coefficients=Sum('coefficient'))['total_coefficients'] or Decimal(0)
            total_pondered = notes_pour_periode.aggregate(total_pondered=Sum('moyenne_ponderee'))['total_pondered'] or Decimal(0)
            moyenne = total_pondered / total_coefficients if total_coefficients > 0 else None
            moyennes_par_periode[periode.periode_name] = moyenne
        else:
            moyennes_par_periode[periode.periode_name] = None
            toutes_periodes_avant = False

    # Calculer la moyenne annuelle si toutes les périodes ont des valeurs
    moyennes = Moyenne.objects.filter(eleve=eleve, periode__in=periodes)
    if toutes_periodes_avant:
        total_moyennes = moyennes.aggregate(total_moyennes=Sum('moyenne'))['total_moyennes'] or Decimal(0)
        moyenne_annuelle = total_moyennes / moyennes.count() if moyennes.count() > 0 else None
    else:
        moyenne_annuelle = None

    
    moyennes_par_categorie = {}
    for note in notes:
        categorie = note.matiere.categorie.nom
        if categorie not in moyennes_par_categorie:
            moyennes_par_categorie[categorie] = note.calculer_moyenne_categorie()
    
    moyennes_classe = Moyenne.objects.filter(eleve__classe_id=classe, periode=trimestre)
    moyenne_max = moyennes_classe.aggregate(Max('moyenne'))['moyenne__max']
    moyenne_min = moyennes_classe.aggregate(Min('moyenne'))['moyenne__min']
    moyenne_generale = moyennes_classe.aggregate(Avg('moyenne'))['moyenne__avg']
    
    try:
        moyenne_trimestre_obj = Moyenne.objects.get(eleve=eleve, periode=trimestre)
        moyenne_trimestre = moyenne_trimestre_obj.moyenne
        rang_trimestre = moyenne_trimestre_obj.rang
    except Moyenne.DoesNotExist:
        # Valeurs par défaut ou gestion alternative
        moyenne_trimestre = None
        rang_trimestre = None
        # Vous pouvez aussi logger cette information
        print(f"Aucune moyenne trouvée pour l'élève {eleve.admin.first_name} et le trimestre {trimestre.periode_name}")

    
    
    # Créer un objet BytesIO pour stocker le PDF
    buffer = BytesIO()
    
    # Créer un canvas PDF
    c = canvas.Canvas(buffer, pagesize=letter)
    c = my_temp(c)

    c.setStrokeColorRGB(0.1,0.8,0.1)
    c.setFillColorRGB(0,0,0)

    
    c.setFont("Helvetica-Bold", 18)
    c.drawString(35, 8.1*inch, f"BULLETIN DE NOTES DU {trimestre.periode_name}")
    
    c.setFont("Helvetica-Bold", 13)
    c.drawString(0, 7.8*inch, "Nom : " + eleve.admin.first_name) 
    c.drawString(0, 7.5*inch, "Prénom : " + eleve.admin.last_name)
    # c.drawString(0, 7.2*inch, "Sexe : " + eleve.gender)
    # c.drawString(80, 7.2*inch, "Statut : " + eleve.statut)
    # c.drawString(200, 7.2*inch, "N° Matricule : " + eleve.numero_matricule)
    # c.drawString(0, 6.9*inch, "Date de Naissance: " + eleve.date_naissance.strftime('%d-%b-%Y'))
    
    c.setFont("Helvetica-Bold", 12)
    c.drawString(4.8*inch, 9.0*inch, 'Année Scolaire: ' + f" {annee_scolaire}")
    table_classe = [
        ["CLASSE", "EFFECTIF"],
        [classe.classe_name, str(effectif_classe)],
        
    ]
    

    # Dessiner le tableau
    table = Table(table_classe, colWidths=[100, 60], rowHeights=14)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.gray),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTSIZE', (0, 0), (-1, -1), 12)
    ]))

    table.wrapOn(c, 4.8*inch, 8.5*inch,)
    table.drawOn(c, 4.8*inch, 8.5*inch,)

    #c.drawString(4.8*inch, 9.0*inch, 'Année Scolaire: ' + f" {annee_scolaire}")
    table_sexe_status = [
        ["SEXE", "STATUT"],
        [eleve.gender, eleve.statut],
        
    ]

     # Dessiner le tableau
    table = Table(table_sexe_status, colWidths=[100, 60], rowHeights=14)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.gray),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTSIZE', (0, 0), (-1, -1), 12)
    ]))

    table.wrapOn(c, 4.8*inch, 7.6*inch,)
    table.drawOn(c, 4.8*inch, 7.6*inch,)

    table_matricule = [
        [f"N° Matricule: {eleve.numero_matricule}"],
        
    ]

     # Dessiner le tableau
    table = Table(table_matricule, colWidths=[160, 0], rowHeights=14)
    table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTSIZE', (0, 0), (-1, -1), 12)
    ]))

    table.wrapOn(c, 4.8*inch, 7.4*inch,)
    table.drawOn(c, 4.8*inch, 7.4*inch,)

    table_date_naissance = [
        [f"Date de Nais: {eleve.date_naissance.strftime('%d-%b-%Y')}"]
        
    ]

     # Dessiner le tableau
    table = Table(table_date_naissance, colWidths=[160, 0], rowHeights=14)
    table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTSIZE', (0, 0), (-1, -1), 12)
    ]))

    table.wrapOn(c, 4.8*inch, 7.2*inch,)
    table.drawOn(c, 4.8*inch, 7.2*inch,)
    
    
    # Récupérer le chemin de l'image de profil de l'élève
    # profile_name = eleve.profile_pic.name.lstrip("/media/")
    # image_path = os.path.join(settings.MEDIA_ROOT, profile_name).replace("\\", "/")

    # print("🖼️ Image Path utilisé:", image_path)

    # # Vérification que le fichier existe
    # if not os.path.exists(image_path):
    #     raise OSError(f"Cannot open resource: {image_path}")

    # try:
    #     with PILImage.open(image_path) as im:
    #         im = im.convert("RGB")  # assure un vrai format compatible
    #         temp_img = BytesIO()
    #         im.save(temp_img, format="JPEG")
    #         temp_img.seek(0)
    #         img_reader = ImageReader(temp_img)
    #         c.drawImage(img_reader, 5.5 * inch, 6.8 * inch, width=100, height=120)
    # except Exception as e:
    #     print(f"⚠️ Erreur lecture image: {e}")


    col_widths = [90, 50, 50, 50, 50, 30, 50,40,100, 80]

    # Convertir le HTML en tableau pour l'ajouter au PDF

    totals_row = [
    ['Totaux :', '', '', '', '', f'{total_coefficients}', f'{"{:.2f}".format(total_pondered)}']
    + [''] * 2  # Ajouter des colonnes vides pour compenser
    ]
    # Préparer les données pour le tableau des notes
    data = [['Matières', 'Notes de\n classe', 'Devoir', 'Compo', 'Moy', 'Coef', 'Notes', 'Rang', 'Observations', 'Prof chargé']]

    for note in notes:
        data.append([
            note.matiere.matiere_name, 
            'Inapte' if note.matiere.matiere_name=='EPS' and eleve.aptitude_sport=='Inapte' else note.evaluation_classe, 
            'Inapte' if note.matiere.matiere_name=='EPS' and eleve.aptitude_sport=='Inapte' else note.devoir, 
            'Inapte' if note.matiere.matiere_name=='EPS' and eleve.aptitude_sport=='Inapte' else note.composition, 
            '  ' if note.matiere.matiere_name=='EPS' and eleve.aptitude_sport=='Inapte' else "{:.2f}".format(note.moyenne_note),  # Formatage de la moyenne avec deux chiffres après la virgule
            note.coefficient, 
            "{:.2f}".format(note.moyenne_ponderee) if note.moyenne_ponderee is not None else ' ',  # Formatage de la moyenne pondérée avec deux chiffres après la virgule
            '  ' if note.matiere.matiere_name=='EPS' and eleve.aptitude_sport=='Inapte' else f"{note.rang_matiere}{'er' if note.rang_matiere == 1 and eleve.gender == 'M' else 'ère' if note.rang_matiere == 1 and eleve.gender == 'F' else 'ème'}", 
            'INAPTE' if note.matiere.matiere_name=='EPS' and eleve.aptitude_sport=='Inapte' else 'TRÈS FAIBLE' if note.moyenne_note < 5 else 
            'FAIBLE' if 5 <= note.moyenne_note < 7 else 
            'TRÈS INSUFFISANT' if 7 <= note.moyenne_note < 8 else 
            'INSUFFISANT' if 8 <= note.moyenne_note < 10 else 
            'PASSABLE' if 10 <= note.moyenne_note < 12 else 
            'ASSEZ BIEN' if 12 <= note.moyenne_note < 14 else 
            'BIEN' if 14 <= note.moyenne_note < 16 else 
            'TRÈS BIEN' if 16 <= note.moyenne_note < 18 else 
            'EXCELLENT' , 
            note.matiere.professeur_id.admin.first_name
        ])

    data.extend(totals_row)
    # Créer le tableau
    table = Table(data, colWidths=col_widths, rowHeights=None)
    # Appliquer un style au tableau
    style = TableStyle([('BACKGROUND', (0, 0), (-1, 0), colors.gray),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                        ('GRID', (0, 0), (-1, -1), 1, colors.black)])

    # Appliquer le style à la ligne des totaux 
    total_row_index = len(data) - 1 
    style.add('FONTNAME', (0, total_row_index), (-1, total_row_index), 'Helvetica-Bold') 
    style.add('FONTSIZE', (0, total_row_index), (-1, total_row_index), 13)

    table.setStyle(style)

    # Positionner le tableau sur le canevas
    table.wrapOn(c, 0, 0)
    table.drawOn(c, -60, 220)
    
    c.drawString(-0.4 * inch, 2.8 * inch, f"Moyenne Générale du {trimestre.periode_name} : {moyenne_trimestre:.2f}")
    c.drawString(-0.4 * inch, 2.5 * inch, f"Rang : {rang_trimestre}{'er' if rang_trimestre == 1 and eleve.gender == 'M' else 'ère' if rang_trimestre == 1 and eleve.gender == 'F' else 'ème'}")
    
    y_position = 2.75 * inch
    c.setFont("Helvetica-Bold", 9)
    y_position -= 0.5 * inch

    for periode_name, moyenne in moyennes_par_periode.items():
        if moyenne is None:
            c.drawString(-0.4 * inch, y_position, f"{periode_name}: ---")
        else:
            c.drawString(-0.4 * inch, y_position, f"{periode_name}: {moyenne:.2f}  Rang: {rang_trimestre}{'er' if rang_trimestre == 1 and eleve.gender == 'M' else 'ère' if rang_trimestre == 1 and eleve.gender == 'F' else 'ème'}")
        y_position -= 0.2 * inch

    if moyenne_annuelle is not None:
        c.setFont("Helvetica-Bold", 12)
        c.drawString(-0.4 * inch, y_position, f"Moyenne Annuelle : {moyenne_annuelle:.2f}      Rang: {rang_trimestre}{'er' if rang_trimestre == 1 and eleve.gender == 'M' else 'ère' if rang_trimestre == 1 and eleve.gender == 'F' else 'ème'}")
        
    c.drawString(3.5 * inch, 1.8 * inch, f"Forte Moyenne de la classe : {moyenne_max:.2f}")
    c.drawString(3.5 * inch, 1.6 * inch, f"Faible Moyenne de la classe : {moyenne_min:.2f}")
    c.drawString(3.5 * inch, 1.4 * inch, f"Moyenne Générale de la classe : {moyenne_generale:.2f}")
    

    table_classe = [
        ["Catégories Matières", "Moyenne"],
        
        
    ] 
    for categorie, moyenne in moyennes_par_categorie.items():
        table_classe.append([
            categorie,
            "{:.2f}".format(moyenne),
        ])

    # Dessiner le tableau
    table = Table(table_classe, colWidths=[200, 60], rowHeights=14)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.gray),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTSIZE', (0, 0), (-1, -1), 12)
    ]))
    
    table.wrapOn(c, 3.5 * inch, 2.0 * inch)
    table.drawOn(c, 3.5 * inch, 2.0 * inch)

    
    c.setFont("Helvetica-Bold", 14)

    c.drawString(1.8 * inch, 0.5 * inch, "Observations du conseil")
    c.drawString(1.8 * inch, 0.3 * inch, "______________________")
    c.drawString(1.8 * inch, 0.0 * inch, "______________________")

    c.setFont("Helvetica-Bold", 12)
    import locale
    from datetime import date

    #locale.setlocale(locale.LC_TIME, 'fr_FR.UTF-8')

    # Obtenir la date d'aujourd'hui
    dt = date.today().strftime("%d-%b-%Y")

    c.drawString(4.8 * inch, 1 * inch, "BLITTA, le " + dt)

    c.setFont("Helvetica-Oblique", 12)
    c.drawString(5.3 * inch, 0.6 * inch, "Le Proviseur")
    

    # Tableau de disciplines et d'observations
    table_disciplines = [
        ["TABLEAU D'HONNEUR", ""],
        ["FELICITATIONS", ""],
        ["ENCOURAGEMENTS", ""]
    ]

    # Dessiner le tableau
    table = Table(table_disciplines, colWidths=[114, 40], rowHeights=14)
    table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTSIZE', (0, 0), (-1, -1), 10)
    ]))

    table.wrapOn(c, 1.2 * inch, 0.85 * inch)
    table.drawOn(c, 1.2 * inch, 0.85 * inch)

    # Les sections AVERTISSEMENT et BLAME (sans données)
    # Créer des tables vides pour ces sections

    empty_table_avertissement = [
        ["Absences", ""],
        ["Retards", ""],
        ["Travail", ""],
        ["Discipline", ""],
    ]

    empty_table_blame = [
        ["Travail", ""],
        ["Discipline", ""],
    ]

    # Tableau pour AVERTISSEMENT
    avertissement_table = Table(empty_table_avertissement, colWidths=[60, 30], rowHeights=14)
    avertissement_table.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTSIZE', (0, 0), (-1, -1), 10)
    ]))
    avertissement_table.wrapOn(c, -0.4 * inch, 0.6 * inch)
    avertissement_table.drawOn(c, -0.4 * inch, 0.6 * inch)

    # Tableau pour BLAME
    blame_table = Table(empty_table_blame, colWidths=[60, 30], rowHeights=14)
    blame_table.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTSIZE', (0, 0), (-1, -1), 10)
    ]))
    blame_table.wrapOn(c, -0.4 * inch, 0.0 * inch)
    blame_table.drawOn(c, -0.4 * inch, 0.0 * inch)

    c.setFont("Helvetica-Bold", 8)
    c.drawString(-0.2*inch, 1.45*inch, "AVERTISSEMENT")

    c.setFont("Helvetica-Bold", 8)
    c.drawString(0*inch, 0.4*inch, "BLAME")

    c.setFont("Helvetica-Bold", 12)
    c.drawString(0*inch, -0.2*inch, "Titulaire")

    c.setFont("Helvetica-Bold", 12)
    c.drawString(0*inch, -0.8*inch, classe.titulaire.admin.first_name + "  "+ classe.titulaire.admin.last_name )

    c.showPage()
    c.save()

    # Récupérer le contenu du buffer
    pdf = buffer.getvalue()
    buffer.close()

    # Retourner le PDF en tant que réponse HTTP pour le téléchargement ou l'affichage
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{eleve.admin.first_name}_{eleve.admin.last_name}.pdf"'
    response.write(pdf)
    return response



def resultat_examen_pdf(request, examen_blanc_id):
    examen_blanc = get_object_or_404(ExamenBlanc, pk=examen_blanc_id)
    classe_concerne = examen_blanc.classes_concernees.all().first()
    matieres = Matieres.objects.filter(classe_id=classe_concerne)
    eleves = NumeroTableExamen.objects.filter(examen_blanc=examen_blanc).order_by("rang")
    
    for matiere in matieres:
        matiere.possede_deja_notes = ExamenNote.objects.filter(matiere=matiere, examen=examen_blanc).exists()

    for numero_table_eleve in eleves:
        calculer_moyenne_examen(numero_table_eleve, examen_blanc)
        
    attribuer_rang_examen(examen_blanc)
    
    moyennes_classe = MoyenneExamen.objects.filter(examen=examen_blanc)
    moyenne_max = moyennes_classe.aggregate(Max('moyenne'))['moyenne__max']
    moyenne_min = moyennes_classe.aggregate(Min('moyenne'))['moyenne__min']
    moyenne_generale = moyennes_classe.aggregate(Avg('moyenne'))['moyenne__avg']
    
    # Annotation des élèves avec les moyennes des matières
    for eleve in eleves:
        eleve.moyennes_matieres = [
            eleve.examen_notes.filter(matiere=matiere, examen=examen_blanc).first()
            for matiere in matieres
        ]
        
    #eleves = sorted(eleves, key=lambda e: e.rang if e.rang is not None else float('inf'))
    #eleves = NumeroTableExamen.objects.filter(examen_blanc=examen_blanc).order_by("rang")
                    
    
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(letter), topMargin=20, bottomMargin=20)

    # Préparation des données pour le tableau
    table_data = []

    # En-têtes de colonnes
    headers = ['#', 'Numéro de table','NOM ET PRENOM']
    for matiere in matieres:
        headers.append(str(matiere.matiere_name))
    headers.extend(['Moyenne', 'Rang'])
    table_data.append(headers)

    # Ajout des données des élèves
    for index, eleve in enumerate(eleves, start=1):
        row = [str(index), f"{eleve.numero_table}", f"{eleve.student.admin.first_name} {eleve.student.admin.last_name}"]
        for moyenne_matiere in eleve.moyennes_matieres:
            if moyenne_matiere:
                moyenne = moyenne_matiere.note
            else:
                moyenne = 'N/A'
            row.append(f"{moyenne:.2f}" if isinstance(moyenne, float) else moyenne)
        row.append(f"{eleve.moyenne:.2f}" if eleve.moyenne is not None else 'N/A')
        row.append(
            f"{eleve.rang}er" if eleve.rang == 1 and eleve.student.gender == 'M' else
            f"{eleve.rang}ère" if eleve.rang == 1 and eleve.student.gender == 'F' else
            f"{eleve.rang}ème" if eleve.rang is not None else 'N/A'
        )
        table_data.append(row)

    # Création du tableau avec ReportLab
    table = Table(table_data, repeatRows=1)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.black),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 11),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTSIZE', (0, 0), (-1, -1), 9)
    ]))

    # Préparer les éléments à inclure dans le PDF
    elements = []

    styles = getSampleStyleSheet()

    # Titre et autres informations
    titre = Paragraph(f"RESULTATS  DU {examen_blanc.nom.upper()}", styles['Title'])
    elements.append(titre)
    elements.append(Spacer(1, 12))

    # Tableau des résultats
    elements.append(table)

    # Génération du PDF
    doc.build(elements)

    buffer.seek(0)
    return FileResponse(buffer, as_attachment=True, filename=f'resultat_{examen_blanc.nom}.pdf')

def resultat_classe_pdf(request, trimestre_id, classe_id):
    classe = get_object_or_404(Classes, pk=classe_id)
    trimestre_selected = get_object_or_404(Periode, pk=trimestre_id)
    annee_scolaire = SessionYearModel.get_current_session()
    eleves = Students.objects.filter(classe_id=classe, annee_scolaire=annee_scolaire)
    matieres = Matieres.objects.filter(classe_id=classe.id).order_by("matiere_name")
    trimestres = Periode.objects.filter(annee_scolaire=annee_scolaire)
   
    print(trimestre_id)
    if trimestre_id:
        trimestre_selected = get_object_or_404(Periode, pk=trimestre_id)
    else:
        trimestre_selected = Periode.objects.filter(annee_scolaire=annee_scolaire).first()
    
    trimestre_nom = trimestre_selected.periode_name
    
    # Récupérer les moyennes et les rangs pour chaque élève pour le template
    for eleve in eleves:
        moyenne_trimestre_obj = Moyenne.objects.filter(
            eleve=eleve,
            periode=trimestre_selected
        ).first()
        if moyenne_trimestre_obj:
            eleve.moyenne_trimestre = moyenne_trimestre_obj.moyenne
            eleve.rang_trimestre = moyenne_trimestre_obj.rang
        else:
            eleve.moyenne_trimestre = None
            eleve.rang_trimestre = None
           
    # Annotation des élèves avec les moyennes des matières
    for eleve in eleves:
        eleve.moyennes_matieres = [
            eleve.rangs_matiere.filter(matiere=matiere, periode=trimestre_selected).first()
            for matiere in matieres
        ]
        
    eleves = sorted(eleves, key=lambda e: e.rang_trimestre if e.rang_trimestre is not None else float('inf'))
    
    # Calculer les statistiques par semestre pour la classe
    moyennes_classe = Moyenne.objects.filter(eleve__classe_id=classe, periode=trimestre_selected)
    moyenne_max = moyennes_classe.aggregate(Max('moyenne'))['moyenne__max']
    moyenne_min = moyennes_classe.aggregate(Min('moyenne'))['moyenne__min']
    moyenne_generale = moyennes_classe.aggregate(Avg('moyenne'))['moyenne__avg']
    
    
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(letter), topMargin=20, bottomMargin=20)

    # Préparation des données pour le tableau
    table_data = []

    # En-têtes de colonnes
    headers = ['#', 'NOM ET PRENOM']
    for matiere in matieres:
        headers.append(str(matiere.matiere_name))
    headers.extend(['Moyenne', 'Rang'])
    table_data.append(headers)

    # Ajout des données des élèves
    for index, eleve in enumerate(eleves, start=1):
        row = [str(index), f"{eleve.admin.first_name} {eleve.admin.last_name}"]
        for moyenne_matiere in eleve.moyennes_matieres:
            if moyenne_matiere:
                moyenne = moyenne_matiere.moyenne_matiere
            else:
                moyenne = 'N/A'
            row.append(f"{moyenne:.2f}" if isinstance(moyenne, float) else moyenne)
        row.append(f"{eleve.moyenne_trimestre:.2f}" if eleve.moyenne_trimestre is not None else 'N/A')
        row.append(
            f"{eleve.rang_trimestre}er" if eleve.rang_trimestre == 1 and eleve.gender == 'M' else
            f"{eleve.rang_trimestre}ère" if eleve.rang_trimestre == 1 and eleve.gender == 'F' else
            f"{eleve.rang_trimestre}ème" if eleve.rang_trimestre is not None else 'N/A'
        )
        table_data.append(row)

    # Création du tableau avec ReportLab
    table = Table(table_data, repeatRows=1)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.black),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 11),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTSIZE', (0, 0), (-1, -1), 9)
    ]))

    # Préparer les éléments à inclure dans le PDF
    elements = []

    styles = getSampleStyleSheet()

    # Titre et autres informations
    titre = Paragraph(f"RESULTATS SCOLAIRES DU {trimestre_nom.upper()}<br/>{classe.classe_name}", styles['Title'])
    elements.append(titre)
    elements.append(Spacer(1, 12))

    # Tableau des résultats
    elements.append(table)

    # Génération du PDF
    doc.build(elements)

    buffer.seek(0)
    return FileResponse(buffer, as_attachment=True, filename='resultat_classe.pdf')



def attribuer_rang_annuel(classe, annee_scolaire):
    moyennes_annuelles = MoyenneAnnuelle.objects.filter(eleve__classe_id=classe, annee_scolaire=annee_scolaire).order_by('-moyenne')
    for index, moyenne_annuelle in enumerate(moyennes_annuelles):
        moyenne_annuelle.rang = index + 1
        moyenne_annuelle.save()

from django.db.models.functions import Coalesce
from django.db.models import Value, IntegerField

def resultat_annuel_classe(request, classe_id):
    classe = get_object_or_404(Classes, pk=classe_id)
    annee_scolaire = SessionYearModel.get_current_session()
    eleves = Students.objects.filter(classe_id=classe, annee_scolaire=annee_scolaire)
    matieres = Matieres.objects.filter(classe_id=classe.id).order_by("matiere_name")
    
    # 1. Sélectionner uniquement les périodes avec des moyennes
    trimestres = Periode.objects.filter(
        annee_scolaire=annee_scolaire
    ).filter(
        Exists(Moyenne.objects.filter(periode=OuterRef('pk'), eleve__in=eleves))
    )
    
    # Calculer les moyennes annuelles pour chaque élève
    for eleve in eleves:
        eleve.calculer_moyenne_annuelle(annee_scolaire)
    
    # Attribuer les rangs dans la base de données
    attribuer_rang_annuel(classe, annee_scolaire)
    
    # =========================================================================
    # CORRECTION : On trie directement via la base de données en utilisant l'ID ou une sous-requête
    # =========================================================================
    # On recharge les élèves de la classe mais cette fois-ci ordonnés par le rang enregistré dans MoyenneAnnuelle
    # On utilise Subquery pour récupérer le rang associé à chaque élève pour l'année en cours
    rang_subquery = MoyenneAnnuelle.objects.filter(
        eleve=OuterRef('pk'),
        annee_scolaire=annee_scolaire
    ).values('rang')[:1]

    # On annote le QuerySet avec le rang, on remplace le vide par 999, et on trie !
    eleves = Students.objects.filter(
        classe_id=classe, 
        annee_scolaire=annee_scolaire
    ).annotate(
        rang_calcule=Coalesce(Subquery(rang_subquery), Value(999), output_field=IntegerField())
    ).order_by('rang_calcule')
    # =========================================================================
    
    # Récupérer et associer les variables pour le template (Moyenne, rang et périodes)
    for eleve in eleves:
        moyenne_trimestre_obj = MoyenneAnnuelle.objects.filter(
            eleve=eleve,
            annee_scolaire=annee_scolaire
        ).first()
        
        if moyenne_trimestre_obj:
            eleve.moyenne_annuelle = moyenne_trimestre_obj.moyenne
            eleve.rang_annuel = moyenne_trimestre_obj.rang
        else:
            eleve.moyenne_annuelle = None
            eleve.rang_annuel = None 
            
        # Annotation des périodes
        eleve.moyenne_periodes = [
            Moyenne.objects.filter(eleve=eleve, periode=periode).first() 
            for periode in trimestres
        ]
       
    moyennes_classe = MoyenneAnnuelle.objects.filter(eleve__classe_id=classe, annee_scolaire=annee_scolaire)
    moyenne_max = moyennes_classe.aggregate(Max('moyenne'))['moyenne__max'] or 0.00
    moyenne_min = moyennes_classe.aggregate(Min('moyenne'))['moyenne__min'] or 0.00
    moyenne_generale = moyennes_classe.aggregate(Avg('moyenne'))['moyenne__avg'] or 0.00
    nombre_moyennes = moyennes_classe.filter(moyenne__gte=10).count()
    
    return render(request, 'hod_template/view_annuel_classe_results.html', {
        'classe': classe,
        'eleves': eleves, # Le QuerySet est maintenant parfaitement trié par la BDD
        'annee_scolaire': annee_scolaire,
        'matieres': matieres,
        'trimestres': trimestres,
        'moyenne_max': moyenne_max,
        'moyenne_min': moyenne_min,
        'moyenne_generale': moyenne_generale,
        'nombre_moyennes': nombre_moyennes,
    })

def resultat_annuel_classe_pdf(request, classe_id):
    classe = get_object_or_404(Classes, pk=classe_id)
    annee_scolaire = SessionYearModel.get_current_session()
    eleves = Students.objects.filter(classe_id=classe, annee_scolaire=annee_scolaire)
    matieres = Matieres.objects.filter(classe_id=classe.id).order_by("matiere_name")
    
    # 1. Sélectionner uniquement les périodes avec des moyennes
    trimestres = Periode.objects.filter(
        annee_scolaire=annee_scolaire
    ).filter(
        Exists(Moyenne.objects.filter(periode=OuterRef('pk'), eleve__in=eleves))
    )
    
    # Calculer les moyennes annuelles pour chaque élève
    for eleve in eleves:
        eleve.calculer_moyenne_annuelle(annee_scolaire)
    
    # Attribuer les rangs dans la base de données
    attribuer_rang_annuel(classe, annee_scolaire)
    
    # =========================================================================
    # ÉTAPE 2 : Associer les moyennes/rangs ET ORDONNER PAR RANG (du premier au dernier)
    # =========================================================================
    for eleve in eleves:
        moyenne_trimestre_obj = MoyenneAnnuelle.objects.filter(
            eleve=eleve,
            annee_scolaire=annee_scolaire
        ).first()
        if moyenne_trimestre_obj:
            eleve.moyenne_annuelle = moyenne_trimestre_obj.moyenne
            eleve.rang_annuel = moyenne_trimestre_obj.rang
        else:
            eleve.moyenne_annuelle = None
            # On met un grand nombre (ex: 999) temporairement pour envoyer les élèves sans note à la fin
            eleve.rang_annuel = 999 

    # Tri de la liste des élèves en Python par leur rang annuel (1er, 2ème, 3ème...)
    eleves = sorted(eleves, key=lambda x: x.rang_annuel)
    # =========================================================================
           
    # Annotation des élèves avec les moyennes des matières pour les trimestres valides
    for eleve in eleves:
        eleve.moyenne_periodes = [
            Moyenne.objects.filter(eleve=eleve, periode=periode).first() 
            for periode in trimestres
        ]
       
    moyennes_classe = MoyenneAnnuelle.objects.filter(eleve__classe_id=classe, annee_scolaire=annee_scolaire)
    moyenne_max = moyennes_classe.aggregate(Max('moyenne'))['moyenne__max'] or 0.00
    moyenne_min = moyennes_classe.aggregate(Min('moyenne'))['moyenne__min'] or 0.00
    moyenne_generale = moyennes_classe.aggregate(Avg('moyenne'))['moyenne__avg'] or 0.00
    nombre_moyennes = moyennes_classe.filter(moyenne__gte=10).count()
    
    # Créer une réponse PDF
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="resultats_annuels_classe_{classe.classe_name}.pdf"'

    # Configuration ReportLab
    margin_top = 20
    margin_bottom = 20
    margin_left = 30
    margin_right = 30

    pdf = SimpleDocTemplate(
        response,
        pagesize=A4,
        leftMargin=margin_left,
        rightMargin=margin_right,
        topMargin=margin_top,
        bottomMargin=margin_bottom
    )
      
    styles = getSampleStyleSheet()
    custom_style = ParagraphStyle(
        'CustomStyle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=14,
        leading=16,
    )
    
    elements = []

    title = Paragraph(f"Résultats annuels de la classe {classe.classe_name}", styles['Title'])
    elements.append(title)

    table_data = []

    # En-têtes de colonnes
    headers = ['NOM ET PRENOM', 'SEXE']
    for periode in trimestres:
        headers.append(str(periode.periode_name))
    headers.extend(['Moyenne \n Annuelle', 'Rang', 'Observation'])
    table_data.append(headers)
    
    # Remplissage des lignes (qui sont maintenant bien triées par rang)
    for eleve in eleves:
        row = [
            f"{eleve.admin.first_name}  {eleve.admin.last_name}",
            eleve.gender,
        ]
        for moyennes_periode in eleve.moyenne_periodes:
            moyennes_periode_val = moyennes_periode.moyenne if moyennes_periode else 'N/A'
            if isinstance(moyennes_periode_val, (float, decimal.Decimal)):
                formatted_moyenne = f"{float(moyennes_periode_val):.2f}"
            else:
                formatted_moyenne = moyennes_periode_val
            
            row.append(formatted_moyenne)
            
        moy_annuelle = f"{eleve.moyenne_annuelle:.2f}" if eleve.moyenne_annuelle is not None else "N/A"
        row.append(moy_annuelle)
        
        # Affichage propre du rang (Gestion du cas temporaire 999)
        if eleve.rang_annuel == 999 or eleve.rang_annuel is None:
            rang_str = "N/A"
        else:
            rang_str = (
                f"{eleve.rang_annuel}er" if eleve.rang_annuel == 1 and eleve.gender == 'M' else
                f"{eleve.rang_annuel}ère" if eleve.rang_annuel == 1 and eleve.gender == 'F' else
                f"{eleve.rang_annuel}ème"
            )
        row.append(rang_str)
        row.append('Passe' if eleve.moyenne_annuelle and eleve.moyenne_annuelle >= 10 else 'Redouble')
        
        table_data.append(row)

    # Construction du tableau PDF
    table = Table(table_data, repeatRows=1)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.gray),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTSIZE', (0, 0), (-1, -1), 9)
    ]))

    elements.append(table)
    elements.append(Paragraph("   "))
      
    elements.append(Paragraph(f"Moyenne Annuelle la plus forte de la classe: {moyenne_max:.2f}", custom_style))
    elements.append(Paragraph(f"Moyenne Annuelle la plus faible de la classe: {moyenne_min:.2f}", custom_style))
    elements.append(Paragraph(f"Moyenne Annuelle générale de la classe: {moyenne_generale:.2f}", custom_style))

    pdf.build(elements)
    return response



from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import DisciplineTrimestre, Etablissement, ParametreDocument
from .forms import EtablissementForm, ParametreDocumentForm

@login_required
def etablissement_config(request):
    # Récupère ou crée l'établissement
    etablissement, created = Etablissement.objects.get_or_create(
        id=1  # Vous pouvez adapter pour gérer plusieurs établissements
    )
    
    if request.method == 'POST':
        form = EtablissementForm(request.POST, request.FILES, instance=etablissement)
        if form.is_valid():
            form.save()
            messages.success(request, 'Configuration enregistrée avec succès!')
            return redirect('etablissement_config')
    else:
        form = EtablissementForm(instance=etablissement)
    
    return render(request, 'hod_template/config_etablissement.html', {
        'form': form,
        'etablissement': etablissement
    })

@login_required
def parametre_document_list(request):
    parametres = ParametreDocument.objects.all()
    return render(request, 'hod_template/parametre_document_list.html', {
        'parametres': parametres
    })

@login_required
def parametre_document_create(request):
    etablissement = get_object_or_404(Etablissement, id=1)
    
    if request.method == 'POST':
        form = ParametreDocumentForm(request.POST)
        if form.is_valid():
            parametre = form.save(commit=False)
            parametre.etablissement = etablissement
            parametre.save()
            messages.success(request, 'Paramètre créé avec succès!')
            return redirect('parametre_document_list')
    else:
        form = ParametreDocumentForm()
    
    return render(request, 'hod_template/parametre_document_form.html', {
        'form': form,
        'title': 'Créer un paramètre'
    })

@login_required
def parametre_document_edit(request, pk):
    parametre = get_object_or_404(ParametreDocument, pk=pk)
    
    if request.method == 'POST':
        form = ParametreDocumentForm(request.POST, instance=parametre)
        if form.is_valid():
            form.save()
            messages.success(request, 'Paramètre modifié avec succès!')
            return redirect('parametre_document_list')
    else:
        form = ParametreDocumentForm(instance=parametre)
    
    return render(request, 'hod_template/parametre_document_form.html', {
        'form': form,
        'title': 'Modifier un paramètre'
    })

@login_required
def parametre_document_delete(request, pk):
    parametre = get_object_or_404(ParametreDocument, pk=pk)
    if request.method == 'POST':
        parametre.delete()
        messages.success(request, 'Paramètre supprimé avec succès!')
        return redirect('parametre_document_list')
    
    return render(request, 'hod_template/parametre_document_confirm_delete.html', {
        'parametre': parametre
    })

@login_required
def preview_document(request):
    """Aperçu du document avec les paramètres actuels"""
    etablissement = get_object_or_404(Etablissement, id=1)
    return render(request, 'hod_template/preview_document.html', {
        'etablissement': etablissement
    })


def generer_pdf(data):
    # Créer un buffer pour le PDF
    buffer = BytesIO()
    
    # Créer le canvas PDF
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    
    # Appeler votre fonction avec les données du formulaire
    c = my_temp(c, data)
    
    # Finaliser le PDF
    c.showPage()
    c.save()
    
    # Préparer la réponse
    buffer.seek(0)
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="bulletin_saisi.pdf"'
    
    return response

from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from django.contrib.staticfiles import finders
from reportlab.pdfgen import canvas
from .models import Etablissement, ParametreDocument

from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.lib.units import inch
from django.contrib.staticfiles import finders
from reportlab.pdfgen import canvas
from .models import Etablissement, ParametreDocument
from datetime import date

def my_temp1(c, parametre_id=None):
    """
    Génère un document exactement comme my_temp(c) mais avec les données de la base
    """
    # Récupérer l'établissement
    etablissement = Etablissement.objects.first()
    
    # Récupérer les paramètres du document
    if parametre_id:
        parametres = ParametreDocument.objects.get(id=parametre_id)
    else:
        parametres = ParametreDocument.objects.first()
    
    # Utilisation du format A4
    width, height = A4
    
    # Chemin de l'image d'arrière-plan
    background_image_path = None
    if etablissement.background_image:
        background_image_path = etablissement.background_image.path
    else:
        # Fallback vers l'image statique si pas d'image configurée
        background_image_path = finders.find('dist/img/logo.jpg')
    
    # Dessiner l'image d'arrière-plan
    background_image = ImageReader(background_image_path)
    c.drawImage(background_image, 0, 0, width=width, height=height, preserveAspectRatio=True)
    
    # Dessiner un rectangle semi-transparent par-dessus l'image pour simuler une réduction d'opacité
    c.setFillColorRGB(1, 1, 1)  # Couleur blanche pour le rectangle
    c.setFillAlpha(etablissement.opacite_background if etablissement else 0.9)  # Opacité du rectangle depuis la base
    c.rect(0, 0, width, height, fill=1, stroke=0)

    # Appliquer la translation inch, inch
    c.translate(inch, inch)
    
    # Définir une police de grande taille
    c.setFont("Helvetica-Bold", 12)
    c.setFillColorRGB(0, 0, 0)
    
    # Texte et autres éléments - utilisant les données de l'établissement
    ministere = etablissement.ministere if etablissement else "MINISTERE DE L'EDUCATION NATIONALE"
    c.drawString(-50, 9.5*inch, ministere)
    
    c.setFont("Helvetica-Bold", 8)
    c.line(0.3*inch, 9.4*inch, 1.5*inch, 9.4*inch)

    direction = etablissement.direction_regionale if etablissement else "DIRECTION REGIONALE DE L'EDUCATION, CENTRALE"
    c.drawString(-50, 9.2*inch, direction)
    
    c.line(0.3*inch, 9.1*inch, 1.5*inch, 9.1*inch)

    c.setFont("Helvetica", 6)
    inspection = etablissement.inspection if etablissement else "INSPECTION DE L'ENSEIGNEMENT SECONDAIRE GENERAL DE SOTOUBOUA"
    c.drawString(-50, 8.9*inch, inspection)

    c.line(0.3*inch, 8.7*inch, 1.5*inch, 8.7*inch)

    c.setFont("Helvetica-Bold", 13)
    nom_etablissement = etablissement.nom_etablissement if etablissement else "LYCÉE DE BLITTA"
    c.drawString(-5, 8.5*inch, nom_etablissement)
    
    # Choix des couleurs - utiliser la couleur configurée
    if etablissement and etablissement.couleur_principale:
        # Convertir hex en RGB
        color_hex = etablissement.couleur_principale.lstrip('#')
        color_rgb = tuple(int(color_hex[i:i+2], 16)/255 for i in (0, 2, 4))
        c.setStrokeColorRGB(*color_rgb)
    else:
        c.setStrokeColorRGB(0.1, 0.8, 0.1)  # Vert par défaut
    
    # Logo
    image_path = None
    if etablissement and etablissement.logo:
        image_path = etablissement.logo.path
    else:
        image_path = finders.find('dist/img/logo.jpg')
    
    c.drawImage(image_path, 2.6*inch, 8.3*inch, width=100, height=120)
    
    c.setFillColorRGB(0, 0, 0)  # Couleur de la police
    republique = etablissement.republique if etablissement else 'REPUBLIQUE TOGOLAISE'
    c.drawString(4.7*inch, 9.5*inch, republique)
    
    devise = etablissement.devise if etablissement else 'Travail - Liberté - Patrie'
    c.drawString(4.8*inch, 9.3*inch, devise)

    c.line(6.1*inch, 9.2*inch, 5.1*inch, 9.2*inch)

    # Date actuelle
    dt = date.today().strftime("%d-%b-%Y")
    
    c.setFont("Helvetica", 8)
    c.setFillColorRGB(1, 0, 0)  # Couleur de la police rouge
    
    # Email depuis la base
    email = etablissement.email if etablissement else "mangamanawezou@gmail.com"
    c.drawString(0, -0.9*inch, u"\u00A9" + f" {email}")
    
    # Filigrane - uniquement si activé dans les paramètres
    if parametres and parametres.filigrane_active:
        c.rotate(45)
        c.setFillColorCMYK(0, 0, 0, 0.08)  # Couleur de la police
        c.setFont("Helvetica", 100)
        filigrane = etablissement.texte_filigrane if etablissement else "LYWARA"
        c.drawString(2*inch, 1*inch, filigrane)
        c.rotate(-45)

    return c


def my_temp(c, parametre_id=None, custom_data=None):
    """
    Version de my_temp() qui utilise les données de la base mais respecte exactement
    la structure de l'original
    """
    # Récupérer l'établissement
    etablissement = Etablissement.objects.first()
    
    # Utilisation du format A4
    width, height = A4
    
    # Image d'arrière-plan
    # background_image_path = None
    # if etablissement and etablissement.background_image:
    #     background_image_path = etablissement.background_image.path
    # else:
    #     background_image_path = finders.find('dist/img/logo.jpg')

    background_image_path = finders.find('dist/img/logo.jpg')
    
    background_image = ImageReader(background_image_path)
    c.drawImage(background_image, 0, 0, width=width, height=height, preserveAspectRatio=True)
    
    # Rectangle semi-transparent
    c.setFillColorRGB(1, 1, 1)
    opacite = getattr(etablissement, 'opacite_background', 0.9) if etablissement else 0.9
    c.setFillAlpha(opacite)
    c.rect(0, 0, width, height, fill=1, stroke=0)

    # Translation inch, inch - TOUJOURS appliquée
    c.translate(inch, inch)
    
    # Récupération des valeurs avec fallback aux valeurs d'origine
    ministere = getattr(etablissement, 'ministere', "MINISTERE DE L'EDUCTION NATIONALE")
    direction = getattr(etablissement, 'direction_regionale', "DIRECTION REGIONALE DE L'EDUCATION, CENTRALE")
    inspection = getattr(etablissement, 'inspection', "INSPECTION DE L'ENSEIGNEMENT SECONDAIRE GENERAL DE SOTOUBOUA")
    nom_etablissement = getattr(etablissement, 'nom_etablissement', "LYCÉE DE BLITTA")
    republique = getattr(etablissement, 'republique', 'REPUBLIQUE TOGOLAISE')
    devise = getattr(etablissement, 'devise', 'Travail - Liberté - Patrie')
    email = getattr(etablissement, 'email', 'mangamanawezou@gmail.com')
    filigrane = getattr(etablissement, 'texte_filigrane', 'LYWARA')
    
    # Police et couleurs - identique à l'original
    c.setFont("Helvetica-Bold", 12)
    c.setFillColorRGB(0, 0, 0)
    c.drawString(-50, 9.5*inch, ministere)
    
    c.setFont("Helvetica-Bold", 8)
    c.line(0.3*inch, 9.4*inch, 1.5*inch, 9.4*inch)
    c.drawString(-50, 9.2*inch, direction)
    
    c.line(0.3*inch, 9.1*inch, 1.5*inch, 9.1*inch)

    c.setFont("Helvetica", 6)
    c.drawString(-50, 8.9*inch, inspection)
    c.line(0.3*inch, 8.7*inch, 1.5*inch, 8.7*inch)

    c.setFont("Helvetica-Bold", 13)
    c.drawString(-5, 8.5*inch, nom_etablissement)
    
    # Couleur du trait
    if etablissement and etablissement.couleur_principale:
        color_hex = etablissement.couleur_principale.lstrip('#')
        color_rgb = tuple(int(color_hex[i:i+2], 16)/255 for i in (0, 2, 4))
        c.setStrokeColorRGB(*color_rgb)
    else:
        c.setStrokeColorRGB(0.1, 0.8, 0.1)
    
    # Logo (image_path, 2.6*inch, 8.3*inch, width=100, height=120)
    # logo_path = None
    # if etablissement and etablissement.logo:
    #     logo_path = etablissement.logo.path
    # else:
    #     logo_path = finders.find('dist/img/logo.jpg')

    logo_path = finders.find('dist/img/logo.jpg')
    
    c.drawImage(logo_path, 2.9*inch, 8.3*inch, width=100, height=120)
    
    c.setFillColorRGB(0, 0, 0)
    c.drawString(4.7*inch, 9.5*inch, republique)
    c.drawString(4.8*inch, 9.3*inch, devise)
    c.line(6.1*inch, 9.2*inch, 5.1*inch, 9.2*inch)

    # Date - vous pouvez la personnaliser via custom_data si besoin
    if custom_data and 'date' in custom_data:
        dt = custom_data['date']
    else:
        dt = date.today().strftime("%d-%b-%Y")
    
    c.setFont("Helvetica", 8)
    c.setFillColorRGB(1, 0, 0)
    c.drawString(0, -0.9*inch, u"\u00A9" + f" {email}")
    
    # Filigrane - vérifier si activé
    show_filigrane = True
    if parametre_id:
        try:
            parametres = ParametreDocument.objects.get(id=parametre_id)
            show_filigrane = parametres.filigrane_active
        except ParametreDocument.DoesNotExist:
            pass
    
    if show_filigrane:
        c.rotate(45)
        c.setFillColorCMYK(0, 0, 0, 0.08)
        c.setFont("Helvetica", 100)
        c.drawString(2*inch, 1*inch, filigrane)
        c.rotate(-45)

    return c



def my_temp2(c):
    # Utilisation du format A4
    width, height = A4
    
    # Chemin de l'image d'arrière-plan
    background_image_path = finders.find('dist/img/logo.jpg')
    
    # Dessiner l'image d'arrière-plan
    background_image = ImageReader(background_image_path)
    c.drawImage(background_image, 0, 0, width=width, height=height,preserveAspectRatio=True)
    
    # Dessiner un rectangle semi-transparent par-dessus l'image pour simuler une réduction d'opacité
    c.setFillColorRGB(1, 1, 1)  # Couleur blanche pour le rectangle
    c.setFillAlpha(0.9)  # Opacité du rectangle
    c.rect(0, 0, width, height, fill=1, stroke=0)


    c.translate(inch, inch)
    # Définir une police de grande taille
    c.setFont("Helvetica-Bold", 12)

    c.setFillColorRGB(0, 0, 0)     
    # Texte et autres éléments
    c.drawString(-50, 9.5*inch, "MINISTERE DE L'EDUCTION NATIONALE")
    
    c.setFont("Helvetica-Bold", 8)
    c.line(0.3*inch, 9.4*inch, 1.5*inch, 9.4*inch)

    c.drawString(-50, 9.2*inch, "DIRECTION REGIONALE DE L'EDUCATION, CENTRALE")
    
    c.line(0.3*inch, 9.1*inch, 1.5*inch, 9.1*inch)

    c.setFont("Helvetica", 6)
    c.drawString(-50, 8.9*inch, "INSPECTION DE L'ENSEIGNEMENT SECONDAIRE GENERAL DE SOTOUBOUA")

    c.line(0.3*inch, 8.7*inch, 1.5*inch, 8.7*inch)

    c.setFont("Helvetica-Bold", 13)
    c.drawString(-5, 8.5*inch, "LYCÉE DE BLITTA")
    
    # Choix des couleurs
    c.setStrokeColorRGB(0.1, 0.8, 0.1)
    
    image_path = finders.find('dist/img/logo.jpg')
    c.drawImage(image_path, 2.6*inch, 8.3*inch, width=100, height=120)
    
    c.setFillColorRGB(0, 0, 0)  # Couleur de la police
    c.drawString(4.7*inch, 9.5*inch, 'REPUBLIQUE TOGOLAISE')
    c.drawString(4.8*inch, 9.3*inch, 'Travail - Liberté - Patrie')

    c.line(6.1*inch, 9.2*inch, 5.1*inch, 9.2*inch)

    from datetime import date
    dt = date.today().strftime("%d-%b-%Y")
    
    c.setFont("Helvetica", 8)
    c.setFillColorRGB(1, 0, 0)  # Couleur de la police
    c.drawString(0, -0.9*inch, u"\u00A9"+" mangamanawezou@gmail.com")
    c.rotate(45)
    c.setFillColorCMYK(0, 0, 0, 0.08)  # Couleur de la police
    c.setFont("Helvetica", 100)
    c.drawString(2*inch, 1*inch, "LYWARA")
    c.rotate(-45)

    return c


def download_pdf_preview(request):
    """Génère et télécharge un PDF avec les paramètres configurés"""
    # Récupérer l'établissement
    etablissement = Etablissement.objects.first()
    
    # Créer un buffer pour le PDF
    buffer = BytesIO()
    
    # Créer le canvas PDF
    c = canvas.Canvas(buffer, pagesize=A4)
    
    # Utiliser votre fonction my_temp avec les données de la base
    if etablissement:
        # Version avec données dynamiques
        c = my_temp(c)
    else:
        # Version originale avec valeurs par défaut
        c = my_temp2(c)
    
    # Finaliser le PDF
    c.showPage()
    c.save()
    
    # Récupérer le contenu du buffer
    pdf = buffer.getvalue()
    buffer.close()
    
    # Créer la réponse HTTP
    response = HttpResponse(pdf, content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="document_apercu.pdf"'
    
    return response

#======================================
def generate_student_card_pdf(request, student_id):
    student = get_object_or_404(Students, id=student_id)
    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=A4)

    # Informations de la carte
    p.setFont("Helvetica-Bold", 16)
    p.drawString(100, 800, "Carte Scolaire")

    p.setFont("Helvetica", 12)
    p.drawString(100, 770, f"Nom: {student.admin.last_name}")
    p.drawString(100, 750, f"Prénom: {student.admin.first_name}")
    p.drawString(100, 730, f"Matricule: {student.numero_matricule}")
    p.drawString(100, 710, f"Date de Naissance: {student.date_naissance.strftime('%d/%m/%Y')}")
    p.drawString(100, 690, f"Adresse: {student.address}")
    p.drawString(100, 670, f"Contact Parent: {student.contact_parent}")
    p.drawString(100, 650, f"Aptitude Sportive: {student.aptitude_sport}")

    # Ajouter la photo de profil
    if student.profile_pic:
        profile_pic_path = settings.BASE_DIR + student.profile_pic.name
        profile_pic_full_path = default_storage.path(profile_pic_path)
        p.drawImage(profile_pic_full_path, 400, 700, width=100, height=100)

    # Ajouter le QR code
    if student.qr_code:
        qr_code_path = student.qr_code.name
        qr_code_full_path = default_storage.path(qr_code_path)
        p.drawImage(qr_code_full_path, 100, 550, width=100, height=100)

    p.showPage()
    p.save()

    buffer.seek(0)
    return HttpResponse(buffer, content_type='application/pdf')

def generate_class_student_cards_pdf(request, classe_id):
    classe = get_object_or_404(Classes, pk=classe_id)
    
    # Récupérer l'année scolaire sélectionnée, sinon l'année en cours
    annee_scolaire_id = request.GET.get('annee_scolaire', None)
    
    if annee_scolaire_id:
        annee_scolaire = get_object_or_404(SessionYearModel, pk=annee_scolaire_id)
    else:
        annee_scolaire = SessionYearModel.objects.filter(is_complete=False).first()
    
    students = Students.objects.filter(classe_id=classe, annee_scolaire=annee_scolaire).order_by('admin__first_name')
    
    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=A4)
    
    width, height = A4
    card_width = width / 2 
    card_height = height / 4 
    
    x_offset = 0
    y_offset = height - card_height - 0
    
    cards_per_page = 8
    student_count = 0
    
    for student in students:
        # Nouvelle page après chaque groupe de 8 cartes
        if student_count % cards_per_page == 0 and student_count > 0:
            p.showPage()  # Passer à la page suivante
            x_offset = 0
            y_offset = height - card_height  # Réinitialiser les offsets pour la nouvelle page

        # Positionner les cartes (2 par ligne)
        if student_count % 2 == 0:
            x_offset = 0  # Colonne gauche
            if student_count > 0 and student_count % 8 != 0:  # Ne réduire y_offset que pour les cartes suivantes après la première
                y_offset -= card_height  # Passer à la ligne suivante après deux cartes
        else:
            x_offset = card_width  # Colonne droite
        
        # Dessiner la carte
        
        # Chemin de l'image d'arrière-plan
        background_image_path = finders.find('dist/img/logo.jpg')
        
        # Dessiner l'image d'arrière-plan
        background_image = ImageReader(background_image_path)
        p.drawImage(background_image, x_offset, y_offset, width=card_width, height=card_height,preserveAspectRatio=True)
        
        # Dessiner un rectangle semi-transparent par-dessus l'image pour simuler une réduction d'opacité
        p.setFillColorRGB(1, 1, 1)  # Couleur blanche pour le rectangle
        p.setFillAlpha(0.9)  # Opacité du rectangle
        p.rect(x_offset, y_offset, card_width, card_height, stroke=1, fill=1)
        
        image_path = finders.find('dist/img/Le-drapeau-du-Togo.jpg')
        p.drawImage(image_path, x_offset + 10, y_offset + card_height - 40, width=50, height=30)
        
        image_path = finders.find('dist/img/RT.png')
        p.drawImage(image_path, x_offset + 240, y_offset + card_height - 40, width=40, height=30)
        
        # Ajouter les informations de l'élève
        p.setFillColorRGB(0, 0, 0)
        p.setFont("Helvetica-Bold", 12)
        p.drawString(x_offset + 80, y_offset + card_height - 20, "REPUBLIQUE TOGOLAISE")
        p.setFillColorRGB(0, 0, 1)
        p.setFont("Helvetica-Bold", 11)
        p.drawString(x_offset + 105, y_offset + card_height - 30, "Lycée de BLITTA")
        p.setFillColorRGB(1, 0, 0)
        p.setFont("Helvetica-Bold", 11.5)
        p.drawString(x_offset + 90, y_offset + card_height - 40, "Carte d' Identité Scolaire")
        p.setFillColorRGB(0, 0, 0)
        p.setFont("Helvetica", 6)
        #p.linearGradient(x_offset + 10, y_offset + card_height - 50, x_offset + 200, y_offset + card_height - 50, colors)
        p.line(x_offset + 50, y_offset + card_height - 45, x_offset + 250, y_offset + card_height - 45)
        p.setFont("Helvetica", 11)
        p.setFillColorRGB(0.5, 0, 0.5)
        p.drawString(x_offset + 40, y_offset + card_height - 60, f"Année Scolaire: {student.annee_scolaire.nom}")
        p.setFont("Helvetica", 8)
        p.setFillColorRGB(0, 0, 0)
        p.drawString(x_offset + 10, y_offset + card_height - 70, f"Je soussigné : {student.admin.last_name} ")
        p.setFont("Helvetica", 10)
        p.drawString(x_offset + 10, y_offset + card_height - 80, f"Nom: {student.admin.first_name}")
        p.drawString(x_offset + 10, y_offset + card_height - 90, f"Prénom: {student.admin.last_name}")
        p.drawString(x_offset + 10, y_offset + card_height - 100, f"Matricule: {student.numero_matricule}")
        p.drawString(x_offset + 100, y_offset + card_height - 100, f"Sexe: {student.gender}")
        p.drawString(x_offset + 10, y_offset + card_height - 110, f"Classe: {student.classe_id.classe_name}")
        p.drawString(x_offset + 100, y_offset + card_height - 110, f"Sport: {student.aptitude_sport}")
        p.drawString(x_offset + 10, y_offset + card_height - 120, f"Date de Naissance: {student.date_naissance.strftime('%d/%m/%Y')}")
        p.drawString(x_offset + 10, y_offset + card_height - 130, f"Adresse: {student.address}")
        p.drawString(x_offset + 10, y_offset + card_height - 140, f"Contact Parent: {student.contact_parent}")
        
        # Ajouter la photo de profil
        if student.profile_pic:
            profile_pic_path = settings.BASE_DIR / student.profile_pic.name
            profile_pic_full_path = default_storage.path(profile_pic_path)
            p.drawImage(profile_pic_full_path, x_offset + card_width - 110, y_offset + card_height - 150, width=100, height=100)
        
        # Ajouter le QR code
        if student.qr_code:
            qr_code_full_path = default_storage.path(student.qr_code.name)
            p.drawImage(qr_code_full_path, x_offset + 10, y_offset + 0, width=60, height=60)
        
        student_count += 1
    
    p.showPage()
    p.save()

    buffer.seek(0)
    return HttpResponse(buffer, content_type='application/pdf')

def enregistrer_comportement1(request, student_id):
    student = get_object_or_404(Students, id=student_id)

    if request.method == 'POST':
        aspect = request.POST.get('aspect')
        points = int(request.POST.get('points'))
        periode = request.POST.get('periode')
        comportement = Comportement(aspect=aspect, points=points, student=student, periode=periode, date=datetime.date.today())
        comportement.save()
        return redirect('liste_eleves')  # Remplacez par l'URL appropriée

    return render(request, 'hod_template/enregistrer_comportement.html', {'student': student})

def enregistrer_comportement(request, student_id):
    student = get_object_or_404(Students, id=student_id)
    classe_id=student.classe_id
    periode = Periode.objects.filter(annee_scolaire=SessionYearModel.get_current_session()).first()
    
    if request.method == 'POST':
        aspect = request.POST.get('aspect')
        comportement = Comportement(aspect=aspect, student=student, periode=periode, date=datetime.date.today())
        comportement.save()
        messages.success(request, "L'Aspect a été ajoutée avec succès.")
        return redirect('show-classe', classe_id=classe_id.id)

    return redirect('show-classe', classe_id=classe_id.id)

def scanner_qr_code(request, student_id):
    student = get_object_or_404(Students, id=student_id)
    
    # Supposez que vous utilisez une bibliothèque pour lire le QR code côté client et envoyer les données
    # Traitement pour lire les données du QR code
    
    # Ajoutez les points pour le comportement basé sur le QR code scanné
    comportement = Comportement(aspect='engagement', points=5, student=student, periode=Periode.objects.first(), date=datetime.date.today())
    comportement.save()

    return JsonResponse({'status': 'success'})

def afficher_points(request, student_id):
    student = get_object_or_404(Students, id=student_id)
    periode = Periode.objects.filter(annee_scolaire=SessionYearModel.get_current_session()).first()
    points_totaux_periode = periode.calculer_points_totaux()
    points_totaux_annee = student.annee_scolaire.calculer_points_totaux()

    return render(request, 'hod_template/afficher_points.html', {
        'student': student,
        'points_totaux_periode': points_totaux_periode,
        'points_totaux_annee': points_totaux_annee,
    })


def generate_statistics_for_matiere(matiere, trimestre):
    notes_matiere = Note.objects.filter(matiere=matiere, trimestre=trimestre)
    effectif_classe = notes_matiere.count()
    if effectif_classe == 0:
        return None

    note_minimale = notes_matiere.aggregate(min_note=Min('moyenne_matiere'))['min_note']
    moyenne_classe = notes_matiere.aggregate(avg_note=Avg('moyenne_matiere'))['avg_note']
    note_maximale = notes_matiere.aggregate(max_note=Max('moyenne_matiere'))['max_note']
    nombre_eleves_moyenne_sup_10 = notes_matiere.filter(moyenne_matiere__gte=10).count()
    
    

    intervalles_count = [
        notes_matiere.filter(moyenne_matiere__gte=0, moyenne_matiere__lt=6).count(),
        notes_matiere.filter(moyenne_matiere__gte=6, moyenne_matiere__lt=10).count(),
        notes_matiere.filter(moyenne_matiere__gte=10, moyenne_matiere__lt=15).count(),
        notes_matiere.filter(moyenne_matiere__range=(15, 20)).count()
    ]
    notes_matiere.filter(
        Q(moyenne_matiere__lt=0) | 
        Q(moyenne_matiere__gte=20) | 
        (Q(moyenne_matiere__gte=6) & Q(moyenne_matiere__lt=10)) | 
        (Q(moyenne_matiere__gte=15) & Q(moyenne_matiere__lte=20))
    ).count()


    # Calcul des pourcentages
    total_notes = effectif_classe
    pourcentages = [count / total_notes * 100 for count in intervalles_count]
    
    pourcentage_moyenne = (nombre_eleves_moyenne_sup_10/ effectif_classe) * 100

    return {
        'effectif_classe': effectif_classe,
        'note_minimale': note_minimale,
        'note_maximale': note_maximale,
        'nombre_eleves_moyenne_sup_10': nombre_eleves_moyenne_sup_10,
        'pourcentage_moyenne': pourcentage_moyenne,
        'moyenne_classe': moyenne_classe,
        'intervalles_count': intervalles_count,
        'pourcentages': pourcentages
    }


def generate_table_for_matiere_statistics(matiere, trimestre):
    statistics = generate_statistics_for_matiere(matiere, trimestre)
    if statistics is None:
        return None

    table_data = [matiere.matiere_name, str(statistics['nombre_eleves_moyenne_sup_10']), f"{statistics['pourcentage_moyenne']:.2f}%", str(statistics['note_minimale']), f"{statistics['note_maximale']:.2f}", f"{statistics['moyenne_classe']:.2f}", \
        str(statistics['intervalles_count'][0]), f"{statistics['pourcentages'][0]:.2f}%", str(statistics['intervalles_count'][1]), f"{statistics['pourcentages'][1]:.2f}%", str(statistics['intervalles_count'][2]), \
              f"{statistics['pourcentages'][2]:.2f}%",str(statistics['intervalles_count'][3]), f"{statistics['pourcentages'][3]:.2f}%"] 
    
    #return table_data, table_style
    return table_data

def safe_percentage(part, total):
    return round((part / total) * 100, 2) if total > 0 else 0


def statistique_classe_pdf(request, trimestre_id,classe_id):
    classe = get_object_or_404(Classes, pk=classe_id)
    trimestre_selected = get_object_or_404(Periode, pk=trimestre_id)
    annee_scolaire = SessionYearModel.get_current_session()
    eleves = Students.objects.filter(classe_id=classe, annee_scolaire=annee_scolaire)
    matieres = Matieres.objects.filter(classe_id=classe.id).order_by("matiere_name")
    trimestres = Periode.objects.filter(annee_scolaire=annee_scolaire)
   
    print(trimestre_id)
    if trimestre_id:
        trimestre_selected = get_object_or_404(Periode, pk=trimestre_id)
    else:
        trimestre_selected = Periode.objects.filter(annee_scolaire=annee_scolaire).first()
    
    trimestre_nom = trimestre_selected.periode_name
    
    # Récupérer les moyennes et les rangs pour chaque élève pour le template
    for eleve in eleves:
        moyenne_trimestre_obj = Moyenne.objects.filter(
            eleve=eleve,
            periode=trimestre_selected
        ).first()
        if moyenne_trimestre_obj:
            eleve.moyenne_trimestre = moyenne_trimestre_obj.moyenne
            eleve.rang_trimestre = moyenne_trimestre_obj.rang
        else:
            eleve.moyenne_trimestre = None
            eleve.rang_trimestre = None
           
    # Annotation des élèves avec les moyennes des matières
    for eleve in eleves:
        eleve.moyennes_matieres = [
            eleve.rangs_matiere.filter(matiere=matiere, periode=trimestre_selected).first()
            for matiere in matieres
        ]
        
    eleves = sorted(eleves, key=lambda e: e.rang_trimestre if e.rang_trimestre is not None else float('inf'))
    
    # Calculer les statistiques par semestre pour la classe
    moyennes_classe = Moyenne.objects.filter(eleve__classe_id=classe, periode=trimestre_selected)
    moyenne_generale = moyennes_classe.aggregate(Avg('moyenne'))['moyenne__avg']
    nombre_eleves_moyenne_sup_10 = moyennes_classe.filter(moyenne__gte=10).count()
    
     # Calculez le pourcentage
    total_eleves = moyennes_classe.count()
    pourcentage_moyenne_sup_10 = (nombre_eleves_moyenne_sup_10 / total_eleves) * 100
        # Filtrer les élèves par sexe
    eleves_hommes = moyennes_classe.filter(eleve__gender='M')
    eleves_femmes = moyennes_classe.filter(eleve__gender='F')

    # Filtrer les élèves par sexe ayant une moyenne semestrielle supérieure ou égale à 10
    eleves_moyenne_sup_10_hommes = eleves_hommes.filter(moyenne__gte=10)
    eleves_moyenne_sup_10_femmes = eleves_femmes.filter(moyenne__gte=10)

    # Comptez le nombre d'élèves par sexe avec une moyenne semestrielle supérieure ou égale à 10
    nombre_eleves_moyenne_sup_10_hommes = eleves_moyenne_sup_10_hommes.count()
    nombre_eleves_moyenne_sup_10_femmes = eleves_moyenne_sup_10_femmes.count()

    # Calculez le pourcentage par sexe
    total_hommes = eleves_hommes.count()
    total_femmes = eleves_femmes.count()
    if total_femmes != 0:
        total_femmes = total_femmes
    else:
        total_femmes = 1
    pourcentage_moyenne_sup_10_hommes = safe_percentage(
        nombre_eleves_moyenne_sup_10_hommes, total_hommes
    )

    pourcentage_moyenne_sup_10_femmes = safe_percentage(
        nombre_eleves_moyenne_sup_10_femmes, total_femmes
    )

    pourcentage_moyenne_sup_10 = safe_percentage(
        nombre_eleves_moyenne_sup_10, total_eleves
    )
        # Filtrer les élèves avec une moyenne semestrielle entre 9 et 10
    eleves_notes_entre_9_et_10 = moyennes_classe.filter(moyenne__gte=9, moyenne__lt=10)

    # Comptez le nombre total d'élèves avec une moyenne semestrielle entre 9 et 10
    nombre_eleves_notes_entre_9_et_10 = eleves_notes_entre_9_et_10.count()
    
    # Calculez le pourcentage par sexe pour les notes entre 9 et 10
    pourcentage_notes_entre_9_et_10 = (nombre_eleves_notes_entre_9_et_10 / total_eleves) * 100

        # Filtrer les élèves par sexe ayant une moyenne semestrielle entre 9 et 10
    eleves_notes_entre_9_et_10_hommes = eleves_hommes.filter(moyenne__gte=9, moyenne__lt=10)
    eleves_notes_entre_9_et_10_femmes = eleves_femmes.filter(moyenne__gte=9, moyenne__lt=10)

    # Comptez le nombre d'élèves par sexe avec une moyenne semestrielle entre 9 et 10
    nombre_eleves_notes_entre_9_et_10_hommes = eleves_notes_entre_9_et_10_hommes.count()
    nombre_eleves_notes_entre_9_et_10_femmes = eleves_notes_entre_9_et_10_femmes.count()

    # Calculez le pourcentage par sexe
    pourcentage_notes_entre_9_et_10_hommes = (nombre_eleves_notes_entre_9_et_10_hommes / total_hommes) * 100
    if total_femmes != 0:
        pourcentage_notes_entre_9_et_10_femmes = (nombre_eleves_notes_entre_9_et_10_femmes / total_femmes) * 100
    else:
        pourcentage_notes_entre_9_et_10_femmes = 0
        
        # Filtrer les élèves avec une moyenne semestrielle entre 8 et 9
    eleves_notes_entre_8_et_9 = moyennes_classe.filter(moyenne__gte=8, moyenne__lt=9)

    # Comptez le nombre total d'élèves avec une moyenne semestrielle entre 9 et 10
    nombre_eleves_notes_entre_8_et_9 = eleves_notes_entre_8_et_9.count()
    
    # Calculez le pourcentage par sexe pour les notes entre 9 et 10
    pourcentage_notes_entre_8_et_9 = (nombre_eleves_notes_entre_8_et_9 / total_eleves) * 100

        # Filtrer les élèves par sexe ayant une moyenne semestrielle entre 9 et 10
    eleves_notes_entre_8_et_9_hommes = eleves_hommes.filter(moyenne__gte=8, moyenne__lt=9)
    eleves_notes_entre_8_et_9_femmes = eleves_femmes.filter(moyenne__gte=8, moyenne__lt=9)

    # Comptez le nombre d'élèves par sexe avec une moyenne semestrielle entre 9 et 10
    nombre_eleves_notes_entre_8_et_9_hommes = eleves_notes_entre_8_et_9_hommes.count()
    nombre_eleves_notes_entre_8_et_9_femmes = eleves_notes_entre_8_et_9_femmes.count()

    # Calculez le pourcentage par sexe
    pourcentage_notes_entre_8_et_9_hommes = (nombre_eleves_notes_entre_8_et_9_hommes / total_hommes) * 100
    if total_femmes != 0:
        pourcentage_notes_entre_8_et_9_femmes = (nombre_eleves_notes_entre_8_et_9_femmes / total_femmes) * 100
    else:
        pourcentage_notes_entre_8_et_9_femmes = 0
        
        # Filtrer les élèves avec une moyenne semestrielle entre 7 et 8
    eleves_notes_entre_7_et_8 = moyennes_classe.filter(moyenne__gte=7, moyenne__lt=8)

    # Comptez le nombre total d'élèves avec une moyenne semestrielle entre 9 et 10
    nombre_eleves_notes_entre_7_et_8 = eleves_notes_entre_7_et_8.count()
    
    # Calculez le pourcentage par sexe pour les notes entre 9 et 10
    pourcentage_notes_entre_7_et_8 = (nombre_eleves_notes_entre_7_et_8 / total_eleves) * 100

        # Filtrer les élèves par sexe ayant une moyenne semestrielle entre 9 et 10
    eleves_notes_entre_7_et_8_hommes = eleves_hommes.filter(moyenne__gte=7, moyenne__lt=8)
    eleves_notes_entre_7_et_8_femmes = eleves_femmes.filter(moyenne__gte=7, moyenne__lt=8)

    # Comptez le nombre d'élèves par sexe avec une moyenne semestrielle entre 9 et 10
    nombre_eleves_notes_entre_7_et_8_hommes = eleves_notes_entre_7_et_8_hommes.count()
    nombre_eleves_notes_entre_7_et_8_femmes = eleves_notes_entre_7_et_8_femmes.count()

    # Calculez le pourcentage par sexe
    pourcentage_notes_entre_7_et_8_hommes = (nombre_eleves_notes_entre_7_et_8_hommes / total_hommes) * 100
    if total_femmes != 0:
        pourcentage_notes_entre_7_et_8_femmes = (nombre_eleves_notes_entre_7_et_8_femmes / total_femmes) * 100
    else:
        pourcentage_notes_entre_7_et_8_femmes = 0
        
        # Filtrer les élèves avec une moyenne semestrielle entre 6 et 7
    eleves_notes_entre_6_et_7 = moyennes_classe.filter(moyenne__gte=6, moyenne__lt=7)

    # Comptez le nombre total d'élèves avec une moyenne semestrielle entre 9 et 10
    nombre_eleves_notes_entre_6_et_7 = eleves_notes_entre_6_et_7.count()
    
    # Calculez le pourcentage par sexe pour les notes entre 9 et 10
    pourcentage_notes_entre_6_et_7 = (nombre_eleves_notes_entre_6_et_7 / total_eleves) * 100

        # Filtrer les élèves par sexe ayant une moyenne semestrielle entre 9 et 10
    eleves_notes_entre_6_et_7_hommes = eleves_hommes.filter(moyenne__gte=6, moyenne__lt=7)
    eleves_notes_entre_6_et_7_femmes = eleves_femmes.filter(moyenne__gte=6, moyenne__lt=7)

    # Comptez le nombre d'élèves par sexe avec une moyenne semestrielle entre 9 et 10
    nombre_eleves_notes_entre_6_et_7_hommes = eleves_notes_entre_6_et_7_hommes.count()
    nombre_eleves_notes_entre_6_et_7_femmes = eleves_notes_entre_6_et_7_femmes.count()

    # Calculez le pourcentage par sexe
    pourcentage_notes_entre_6_et_7_hommes = (nombre_eleves_notes_entre_6_et_7_hommes / total_hommes) * 100
    if total_femmes != 0:
        pourcentage_notes_entre_6_et_7_femmes = (nombre_eleves_notes_entre_6_et_7_femmes / total_femmes) * 100
    else:
        pourcentage_notes_entre_6_et_7_femmes = 0
        
        # Filtrer les élèves avec une moyenne semestrielle entre 0 et 6
    eleves_notes_entre_0_et_6 = moyennes_classe.filter(moyenne__gte=0, moyenne__lt=6)

    # Comptez le nombre total d'élèves avec une moyenne semestrielle entre 9 et 10
    nombre_eleves_notes_entre_0_et_6 = eleves_notes_entre_0_et_6.count()
    
    # Calculez le pourcentage par sexe pour les notes entre 9 et 10
    pourcentage_notes_entre_0_et_6 = (nombre_eleves_notes_entre_0_et_6 / total_eleves) * 100

        # Filtrer les élèves par sexe ayant une moyenne semestrielle entre 9 et 10
    eleves_notes_entre_0_et_6_hommes = eleves_hommes.filter(moyenne__gte=0, moyenne__lt=6)
    eleves_notes_entre_0_et_6_femmes = eleves_femmes.filter(moyenne__gte=0, moyenne__lt=6)

    # Comptez le nombre d'élèves par sexe avec une moyenne semestrielle entre 9 et 10
    nombre_eleves_notes_entre_0_et_6_hommes = eleves_notes_entre_0_et_6_hommes.count()
    nombre_eleves_notes_entre_0_et_6_femmes = eleves_notes_entre_0_et_6_femmes.count()

    # Calculez le pourcentage par sexe
    pourcentage_notes_entre_0_et_6_hommes = (nombre_eleves_notes_entre_0_et_6_hommes / total_hommes) * 100
    if total_femmes != 0:
        pourcentage_notes_entre_0_et_6_femmes = (nombre_eleves_notes_entre_0_et_6_femmes / total_femmes) * 100
    else:
        pourcentage_notes_entre_0_et_6_femmes = 0

    

           
    # Récupérer les informations sur les classes avec le décompte des élèves
    classes_info = Classes.objects.annotate(nombre_eleves=Count('students')).prefetch_related('titulaire__admin')
    #classes_info = Classes.objects.annotate(nombre_eleves=Count('students')).select_related('titulaire__admin').order_by('classe_name')


    
    # Trouver les informations de la classe de l'élève dans le résultat annoté
    classe_annotated_info = classes_info.filter(id=classe.id).first()

    if classe_annotated_info:
        effectif_classe = classe_annotated_info.nombre_eleves
        print(f"L'effectif de la classe de l'élève est de : {effectif_classe}")
    else:
        print("Classe non trouvée ou aucun effectif annoté pour cette classe")



    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(letter), topMargin=20, bottomMargin=20)

   
    table_data = []
    intervalle_notes = ["[10; 20]", "[9; 10[", "[8; 9[", "[7; 8[", "[6; 7[", "[0; 6["]

    # En-têtes de colonnes
    headers = ['#','Intervalle de Notes', "Nbre d'élèves", "Pourcentage","Nbre de Garçons", "Pourcentage de Garçons", "Nbre de Filles", "Pourcentage de Filles"]
    
    table_data.append(headers)

    rows=[['1',"[10;    20]", nombre_eleves_moyenne_sup_10, f"{pourcentage_moyenne_sup_10:.2f}%", nombre_eleves_moyenne_sup_10_hommes, \
        f"{pourcentage_moyenne_sup_10_hommes:.2f}%", nombre_eleves_moyenne_sup_10_femmes, f"{pourcentage_moyenne_sup_10_femmes:.2f}%"],
         ['2',"[9;      10[", nombre_eleves_notes_entre_9_et_10, f"{pourcentage_notes_entre_9_et_10:.2f}%", nombre_eleves_notes_entre_9_et_10_hommes, \
        f"{pourcentage_notes_entre_9_et_10_hommes:.2f}%", nombre_eleves_notes_entre_9_et_10_femmes, f"{pourcentage_notes_entre_9_et_10_femmes:.2f}%"],
         ['3',"[8;       9[", nombre_eleves_notes_entre_8_et_9, f"{pourcentage_notes_entre_8_et_9:.2f}%", nombre_eleves_notes_entre_8_et_9_hommes, \
        f"{pourcentage_notes_entre_8_et_9_hommes:.2f}%", nombre_eleves_notes_entre_8_et_9_femmes, f"{pourcentage_notes_entre_8_et_9_femmes:.2f}%"],
         ['4',"[7;       8[", nombre_eleves_notes_entre_7_et_8, f"{pourcentage_notes_entre_7_et_8:.2f}%", nombre_eleves_notes_entre_7_et_8_hommes, \
        f"{pourcentage_notes_entre_7_et_8_hommes:.2f}%", nombre_eleves_notes_entre_7_et_8_femmes, f"{pourcentage_notes_entre_7_et_8_femmes:.2f}%"],
         ['5',"[6;       7[", nombre_eleves_notes_entre_6_et_7, f"{pourcentage_notes_entre_6_et_7:.2f}%", nombre_eleves_notes_entre_6_et_7_hommes, \
        f"{pourcentage_notes_entre_6_et_7_hommes:.2f}%", nombre_eleves_notes_entre_6_et_7_femmes, f"{pourcentage_notes_entre_6_et_7_femmes:.2f}%"],
         ['6',"[0;       6[", nombre_eleves_notes_entre_0_et_6, f"{pourcentage_notes_entre_0_et_6:.2f}%", nombre_eleves_notes_entre_0_et_6_hommes, \
        f"{pourcentage_notes_entre_0_et_6_hommes:.2f}%", nombre_eleves_notes_entre_0_et_6_femmes, f"{pourcentage_notes_entre_0_et_6_femmes:.2f}%"],
         
         ]
    for row in rows:
        table_data.append(row)
    
    

    # Création du tableau avec ReportLab
    table = Table(table_data, repeatRows=1)

    # Appliquer un style au tableau
    table = Table(table_data, repeatRows=1)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.gray),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 11),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
        ('BACKGROUND', (0, 1), (-1, -1), colors.white),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTSIZE', (0, 0), (-1, -1), 11)
    ]))

    styles = getSampleStyleSheet()

    # Ajoutez le tableau à la liste d'éléments
    # Liste pour contenir les éléments à ajouter au document
    elements = []

    heading_style = getSampleStyleSheet()['Heading1']
    heading_style.alignment = 1  # 0=Left, 1=Center, 2=Right
    elements.append(Paragraph("LYCÉE DE BLITTA", heading_style))
    title_style = getSampleStyleSheet()['Heading2']
    title_style.alignment = 1
    elements.append(Paragraph(f"STATISTIQUE de la classe de  {classe.classe_name} du {trimestre_nom}", title_style))
    
    title_style = getSampleStyleSheet()['Heading3']
    title_style.alignment = 0
    elements.append(Paragraph(f"Effectif: {effectif_classe} ", title_style))
    

    elements.append(table)
    
    # Générer le pied de page du document PDF
    footing_style = getSampleStyleSheet()['Heading3']
    footing_style.alignment = 1

    elements.append(Paragraph("   ", footing_style))

    heading_style = styles['Heading2']
    elements.append(Paragraph("Statistiques par Matière:", heading_style))
    
    # Générer les tables de statistiques pour chaque matière
    matiere_table_data = []
    headers = ['Matière', 'Nbre de \n Moyenne', 'Pourcentage','Note min', 'Note Max', 'Moy', 'Notes \n (0-6)', 'Pourcentage\n(0-6)', 'Notes \n (6-10)',  
             'Pourcentage\n (6-10)', 'Notes\n (10-15)', 'Pourcentage\n (10-15)','Notes\n (15-20)', 'Pourcentage \n(15-20)']
    matiere_table_data.append(headers)

    matiere_tables = []
    for matiere in matieres:
        table = generate_table_for_matiere_statistics(matiere, trimestre_selected)
        if table:
            matiere_tables.append(table)

    # Ajoutez chaque ligne de données au tableau principal
    for table in matiere_tables:
        matiere_table_data.append(table)

    # Création du tableau avec ReportLab
    matiere_table = Table(matiere_table_data, repeatRows=1, rowHeights=None)

    # Appliquer un style au tableau
    matiere_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.gray),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 11),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
        ('BACKGROUND', (0, 1), (-1, -1), colors.white),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTSIZE', (0, 0), (-1, -1), 9)
    ]))

    elements.append(matiere_table)


    
    
    
    # Ajoutez les éléments à chaque page
    doc.build(elements)

    # Obtenez le PDF généré à partir du tampon
    pdf = buffer.getvalue()
    buffer.close()

    # Utilisez le contenu du PDF comme réponse HTTP
    response = HttpResponse(pdf, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="Résultats_de_{classe.classe_name}.pdf"'
    return response




def generate_graphique_pdf(request, trimestre_id, classe_id):
    classe = get_object_or_404(Classes, pk=classe_id)
    trimestre_selected = get_object_or_404(Periode, pk=trimestre_id)
    annee_scolaire = SessionYearModel.get_current_session()
    eleves = Students.objects.filter(classe_id=classe, annee_scolaire=annee_scolaire)
    matieres = Matieres.objects.filter(classe_id=classe.id).order_by("matiere_name")
    trimestres = Periode.objects.filter(annee_scolaire=annee_scolaire)
   
    if trimestre_id:
        trimestre_selected = get_object_or_404(Periode, pk=trimestre_id)
    else:
        trimestre_selected = Periode.objects.filter(annee_scolaire=annee_scolaire).first()
    
    trimestre_nom = trimestre_selected.periode_name
    
    #matieres = Matieres.objects.filter(notes__trimestre=trimestre_selected, notes__eleve__classe=classe).distinct()

    # Calcul du nombre d'élèves ayant la moyenne par matière et par sexe
    data = {'matieres': [], 'moyenne_par_matiere': [], 'nombre_de_9_par_matiere': [], 'nombre_de_8_par_matiere': [], 'nombre_de_7_par_matiere': [], 'nombre_de_6_par_matiere': [], 'moyenne_par_sexe': {'M': [], 'F': []}, 'nombre_de_9_par_sexe': {'M': [], 'F': []}, 'nombre_de_8_par_sexe': {'M': [], 'F': []}, 'nombre_de_7_par_sexe': {'M': [], 'F': []}, 'nombre_de_6_par_sexe': {'M': [], 'F': []}, 'pourcentage_moyenne_par_matiere': [], 'pourcentage_notes_8_par_matiere': [], 'pourcentage_notes_7_par_matiere': [], 'pourcentage_notes_6_par_matiere': [], 'pourcentage_moyenne_par_sexe': {'M': [], 'F': []}}

    content = []

    # Ajouter le titre du document
    styles = getSampleStyleSheet()
    title_style = styles['Title']
    content.append(Paragraph(f"Statistiques pour la classe {classe.classe_name}", title_style))


    for matiere in matieres:
        eleves_matiere = Note.objects.filter(matiere=matiere, trimestre=trimestre_selected)
        
        # Filter out the Notes with moyenne_matiere as None
        eleves_matiere = [note for note in eleves_matiere if note.moyenne_matiere is not None]
        
        eleves_moyenne = [eleve for eleve in eleves_matiere if eleve.moyenne_matiere >= 10]
        
        data['matieres'].append(matiere.matiere_name)
        data['moyenne_par_matiere'].append(len(eleves_moyenne))
        
        total_eleves = len(eleves_matiere)
        pourcentage_moyenne = (len(eleves_moyenne) / total_eleves) * 100 if total_eleves > 0 else 0
        
        
        data['pourcentage_moyenne_par_matiere'].append(pourcentage_moyenne)
        

        eleves_moyenne_par_sexe = {'M': 0, 'F': 0}
        for eleve in eleves_moyenne:
            eleves_moyenne_par_sexe[eleve.eleve.gender] += 1

        data['moyenne_par_sexe']['M'].append(eleves_moyenne_par_sexe['M'])
        data['moyenne_par_sexe']['F'].append(eleves_moyenne_par_sexe['F'])

        pourcentage_moyenne_homme = (eleves_moyenne_par_sexe['M'] / total_eleves) * 100 if total_eleves > 0 else 0
        pourcentage_moyenne_femme = (eleves_moyenne_par_sexe['F'] / total_eleves) * 100 if total_eleves > 0 else 0

        data['pourcentage_moyenne_par_sexe']['M'].append(pourcentage_moyenne_homme)
        data['pourcentage_moyenne_par_sexe']['F'].append(pourcentage_moyenne_femme)

        

    # ... (copiez le reste de votre logique de récupération des données)

    # template = get_template("hod_template/show-classe-statistiques.html")
    # context = {'classe': classe, 'eleves': eleves, 'matieres': matieres, 'trimestre': trimestre_selected, 'chart_data': data}

    # html = template.render(context)
    buffer = BytesIO()

    # Créer le document PDF
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()

    # Ajouter les graphiques dans le document PDF
    moyenne_par_matiere_chart = create_chart(data['matieres'], data['moyenne_par_matiere'], "Nombre d'élèves avec moyenne par matière")
    moyenne_par_sexe_chart = create_dual_chart(data['matieres'], data['moyenne_par_sexe']['M'], data['moyenne_par_sexe']['F'], "Nombre d'élèves avec moyenne par matière et par sexe")

    content.append(Image(moyenne_par_matiere_chart, width=500, height=400))
    content.append(Image(moyenne_par_sexe_chart, width=500, height=400))
    
    
    
    # Construire le document PDF
    doc.build(content)

    # Récupérer le PDF généré
    pdf = buffer.getvalue()
    buffer.close()

    # Renvoyer la réponse HTTP avec le PDF en pièce jointe
    response = HttpResponse(pdf, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="statistiques_{classe.classe_name}.pdf"'
    return response



def create_chart(labels, values, title):
    positions = range(len(labels))
    plt.bar( labels, values, color=(0.29, 0.75, 0.75, 0.2), edgecolor=(0.29, 0.75, 0.75, 1))
    for position, value in zip(positions, values):
        plt.text(position, value, str(value), ha='center', va='bottom')
        
    plt.title(title)
    plt.xlabel('Matières')
    plt.ylabel("Nombre d'élèves")
    chart_buffer = BytesIO()
    plt.savefig(chart_buffer, format='png', bbox_inches='tight', pad_inches=0.1)
    plt.close()
    return chart_buffer

def create_dual_chart(labels, values_m, values_f, title):
    bar_width = 0.35
    positions_m = range(len(labels))
    positions_f = [pos + bar_width for pos in positions_m]

    plt.bar(positions_m, values_m, width=bar_width, color=(1, 0.39, 0.52, 0.7), edgecolor=(0.25, 0.39, 0.52, 0.25), label='Masculin')
    plt.bar(positions_f, values_f, width=bar_width, color=(0.21, 0.64, 0.92, 0.7), edgecolor=(0.21, 0.64, 0.92, 1), label='Féminin')

    for pos_m, value_m, pos_f, value_f in zip(positions_m, values_m, positions_f, values_f):
        plt.text(pos_m, value_m, str(value_m), ha='center', va='bottom')
        plt.text(pos_f, value_f, str(value_f), ha='center', va='bottom')

    plt.title(title)
    plt.xlabel('Matières')
    plt.ylabel("Nombre d'élèves")
    plt.xticks(positions_m, labels)
    plt.legend()
    plt.tight_layout()
    chart_buffer = BytesIO()
    plt.savefig(chart_buffer, format='png', bbox_inches='tight', pad_inches=0.1)
    plt.close()
    return chart_buffer


# views.py - Ajoutez ces nouvelles vues

def selection_statistiques(request):
    """Vue pour sélectionner la classe et le trimestre"""
    annee_scolaire = SessionYearModel.get_current_session()
    classes = Classes.objects.all()
    trimestres = Periode.objects.filter(annee_scolaire=annee_scolaire)
    
    context = {
        'classes': classes,
        'trimestres': trimestres,
    }
    return render(request, 'hod_template/selection_statistiques.html', context)

def statistiques_classe_html(request, classe_id, trimestre_id):
    """Vue pour afficher les statistiques d'une classe au format HTML"""
    classe = get_object_or_404(Classes, pk=classe_id)
    trimestre_selected = get_object_or_404(Periode, pk=trimestre_id)
    annee_scolaire = SessionYearModel.get_current_session()
    eleves = Students.objects.filter(classe_id=classe, annee_scolaire=annee_scolaire)
    matieres = Matieres.objects.filter(classe_id=classe.id).order_by("matiere_name")
    
    # Récupérer les moyennes et les rangs pour chaque élève
    for eleve in eleves:
        moyenne_trimestre_obj = Moyenne.objects.filter(
            eleve=eleve,
            periode=trimestre_selected
        ).first()
        if moyenne_trimestre_obj:
            eleve.moyenne_trimestre = moyenne_trimestre_obj.moyenne
            eleve.rang_trimestre = moyenne_trimestre_obj.rang
        else:
            eleve.moyenne_trimestre = None
            eleve.rang_trimestre = None
            
        # Annotation des élèves avec les moyennes des matières
        eleve.moyennes_matieres = [
            eleve.rangs_matiere.filter(matiere=matiere, periode=trimestre_selected).first()
            for matiere in matieres
        ]
    
    # Trier les élèves par rang
    eleves = sorted(eleves, key=lambda e: e.rang_trimestre if e.rang_trimestre is not None else float('inf'))
    
    # Calculer les statistiques générales de la classe
    moyennes_classe = Moyenne.objects.filter(eleve__classe_id=classe, periode=trimestre_selected)
    total_eleves = moyennes_classe.count()
    
    if total_eleves > 0:
        moyenne_generale = moyennes_classe.aggregate(Avg('moyenne'))['moyenne__avg'] or 0
        nombre_eleves_moyenne_sup_10 = moyennes_classe.filter(moyenne__gte=10).count()
        
        # Statistiques par sexe
        eleves_hommes = moyennes_classe.filter(eleve__gender='M')
        eleves_femmes = moyennes_classe.filter(eleve__gender='F')
        
        total_hommes = eleves_hommes.count()
        total_femmes = eleves_femmes.count()
        
        # Distribution des notes
        intervalles = [
            {'min': 0, 'max': 6, 'label': '[0-6['},
            {'min': 6, 'max': 8, 'label': '[6-8['},
            {'min': 8, 'max': 10, 'label': '[8-10['},
            {'min': 10, 'max': 12, 'label': '[10-12['},
            {'min': 12, 'max': 14, 'label': '[12-14['},
            {'min': 14, 'max': 16, 'label': '[14-16['},
            {'min': 16, 'max': 18, 'label': '[16-18['},
            {'min': 18, 'max': 20, 'label': '[18-20]'},
        ]
        
        distribution = []
        for intervalle in intervalles:
            # 1. On prépare les filtres de base
            filtres = {'moyenne__gte': intervalle['min']}
            
            # 2. On choisit dynamiquement le filtre de fin (strictement inférieur ou inférieur ou égal)
            if intervalle['max'] < 20:
                filtres['moyenne__lt'] = intervalle['max']
            else:
                filtres['moyenne__lte'] = 20
                
            # 3. On applique les filtres avec **
            count = moyennes_classe.filter(**filtres).count()
            
            distribution.append({
                'label': intervalle['label'],
                'count': count,
                'percentage': (count / total_eleves * 100) if total_eleves > 0 else 0
            })
        
        # Statistiques par matière
        stats_matieres = []
        for matiere in matieres:
            stats = generate_statistics_for_matiere(matiere, trimestre_selected)
            if stats:
                stats['matiere'] = matiere
                stats_matieres.append(stats)
        
        context = {
            'classe': classe,
            'trimestre': trimestre_selected,
            'trimestre_nom': trimestre_selected.periode_name,
            'annee_scolaire': annee_scolaire,
            'eleves': eleves,
            'matieres': matieres,
            'total_eleves': total_eleves,
            'moyenne_generale': moyenne_generale,
            'nombre_eleves_moyenne_sup_10': nombre_eleves_moyenne_sup_10,
            'pourcentage_reussite': (nombre_eleves_moyenne_sup_10 / total_eleves * 100) if total_eleves > 0 else 0,
            'total_hommes': total_hommes,
            'total_femmes': total_femmes,
            'distribution': distribution,
            'stats_matieres': stats_matieres,
            'current_year': datetime.now().year,
        }
    else:
        context = {
            'classe': classe,
            'trimestre': trimestre_selected,
            'trimestre_nom': trimestre_selected.periode_name,
            'annee_scolaire': annee_scolaire,
            'total_eleves': 0,
            'error_message': "Aucune note enregistrée pour ce trimestre",
        }
    
    return render(request, 'hod_template/statistiques_classe.html', context)

def telecharger_statistiques_pdf(request, classe_id, trimestre_id):
    """Télécharger les statistiques au format PDF"""
    return statistique_classe_pdf(request, trimestre_id, classe_id)


# Dans views.py, ajoutez cette fonction de redirection
def afficher_statistiques(request):
    """Redirige vers la page des statistiques après sélection"""
    classe_id = request.GET.get('classe_id')
    trimestre_id = request.GET.get('trimestre_id')
    
    if classe_id and trimestre_id:
        return redirect('statistiques_classe', classe_id=classe_id, trimestre_id=trimestre_id)
    else:
        return redirect('selection_statistiques')


# views.py - Ajoutez ces nouvelles vues

def selection_multiclasses(request):
    """Vue pour sélectionner plusieurs classes et un trimestre"""
    annee_scolaire = SessionYearModel.get_current_session()
    classes = Classes.objects.all()
    trimestres = Periode.objects.filter(annee_scolaire=annee_scolaire)
    
    context = {
        'classes': classes,
        'trimestres': trimestres,
    }
    return render(request, 'hod_template/selection_multiclasses.html', context)

def statistiques_multiclasses_html(request):
    """Vue pour afficher les statistiques de plusieurs classes fusionnées"""
    classe_ids = request.GET.getlist('classe_ids')
    trimestre_id = request.GET.get('trimestre_id')
    
    if not classe_ids or not trimestre_id:
        return redirect('selection_multiclasses')
    
    trimestre_selected = get_object_or_404(Periode, pk=trimestre_id)
    annee_scolaire = SessionYearModel.get_current_session()
    
    # Récupérer toutes les classes sélectionnées
    classes = Classes.objects.filter(id__in=classe_ids)
    classes_noms = ", ".join([classe.classe_name for classe in classes])
    
    # Récupérer tous les élèves des classes sélectionnées
    eleves = Students.objects.filter(
        classe_id__in=classe_ids, 
        annee_scolaire=annee_scolaire
    )
    
    # Récupérer toutes les matières des classes sélectionnées
    matieres = Matieres.objects.filter(classe_id__in=classe_ids).distinct().order_by("matiere_name")
    
    # Récupérer les moyennes et les rangs pour chaque élève
    for eleve in eleves:
        moyenne_trimestre_obj = Moyenne.objects.filter(
            eleve=eleve,
            periode=trimestre_selected
        ).first()
        if moyenne_trimestre_obj:
            eleve.moyenne_trimestre = moyenne_trimestre_obj.moyenne
            eleve.rang_trimestre = moyenne_trimestre_obj.rang
        else:
            eleve.moyenne_trimestre = None
            eleve.rang_trimestre = None
            
        # Annotation des élèves avec les moyennes des matières
        eleve.moyennes_matieres = [
            eleve.rangs_matiere.filter(matiere=matiere, periode=trimestre_selected).first()
            for matiere in matieres
        ]
    
    # Filtrer les élèves qui ont une moyenne (ceux qui ont des notes)
    eleves_avec_moyenne = [e for e in eleves if e.moyenne_trimestre is not None]
    
    # Trier les élèves par rang (si disponible) ou par moyenne
    if eleves_avec_moyenne:
        eleves_avec_moyenne = sorted(
            eleves_avec_moyenne, 
            key=lambda e: e.rang_trimestre if e.rang_trimestre is not None else float('inf')
        )
    
    # Calculer les statistiques générales pour le groupe
    total_eleves = len(eleves_avec_moyenne)
    
    if total_eleves > 0:
        # Calculer la moyenne générale du groupe
        moyennes_list = [e.moyenne_trimestre for e in eleves_avec_moyenne if e.moyenne_trimestre is not None]
        moyenne_generale = sum(moyennes_list) / len(moyennes_list) if moyennes_list else 0
        
        # Nombre d'élèves avec moyenne >= 10
        nombre_eleves_moyenne_sup_10 = len([e for e in eleves_avec_moyenne if e.moyenne_trimestre >= 10])
        
        # Statistiques par sexe
        eleves_hommes = [e for e in eleves_avec_moyenne if e.gender == 'M']
        eleves_femmes = [e for e in eleves_avec_moyenne if e.gender == 'F']
        
        total_hommes = len(eleves_hommes)
        total_femmes = len(eleves_femmes)
        
        # Distribution des notes
        intervalles = [
            {'min': 0, 'max': 6, 'label': '[0-6['},
            {'min': 6, 'max': 8, 'label': '[6-8['},
            {'min': 8, 'max': 10, 'label': '[8-10['},
            {'min': 10, 'max': 12, 'label': '[10-12['},
            {'min': 12, 'max': 14, 'label': '[12-14['},
            {'min': 14, 'max': 16, 'label': '[14-16['},
            {'min': 16, 'max': 18, 'label': '[16-18['},
            {'min': 18, 'max': 20, 'label': '[18-20]'},
        ]
        
        distribution = []
        for intervalle in intervalles:
            if intervalle['max'] == 20:
                count = len([e for e in eleves_avec_moyenne if e.moyenne_trimestre >= intervalle['min'] and e.moyenne_trimestre <= intervalle['max']])
            else:
                count = len([e for e in eleves_avec_moyenne if e.moyenne_trimestre >= intervalle['min'] and e.moyenne_trimestre < intervalle['max']])
            distribution.append({
                'label': intervalle['label'],
                'count': count,
                'percentage': (count / total_eleves * 100) if total_eleves > 0 else 0
            })
        
        # Statistiques par matière pour le groupe
        stats_matieres = []
        for matiere in matieres:
            # Récupérer les notes de tous les élèves du groupe pour cette matière
            notes_matiere = Note.objects.filter(
                matiere=matiere,
                trimestre=trimestre_selected,
                eleve__in=eleves
            )
            
            if notes_matiere.exists():
                effectif_classe = notes_matiere.count()
                note_minimale = notes_matiere.aggregate(Min('moyenne_matiere'))['moyenne_matiere__min']
                moyenne_classe = notes_matiere.aggregate(Avg('moyenne_matiere'))['moyenne_matiere__avg']
                note_maximale = notes_matiere.aggregate(Max('moyenne_matiere'))['moyenne_matiere__max']
                nombre_eleves_moyenne_sup_10 = notes_matiere.filter(moyenne_matiere__gte=10).count()
                
                # Calcul des intervalles
                intervalles_count = [
                    notes_matiere.filter(moyenne_matiere__gte=0, moyenne_matiere__lt=6).count(),
                    notes_matiere.filter(moyenne_matiere__gte=6, moyenne_matiere__lt=10).count(),
                    notes_matiere.filter(moyenne_matiere__gte=10, moyenne_matiere__lt=15).count(),
                    notes_matiere.filter(moyenne_matiere__range=(15, 20)).count()
                ]
                
                pourcentages = [count / effectif_classe * 100 for count in intervalles_count]
                pourcentage_moyenne = (nombre_eleves_moyenne_sup_10 / effectif_classe) * 100
                
                stats_matieres.append({
                    'matiere': matiere,
                    'effectif_classe': effectif_classe,
                    'note_minimale': note_minimale,
                    'note_maximale': note_maximale,
                    'nombre_eleves_moyenne_sup_10': nombre_eleves_moyenne_sup_10,
                    'pourcentage_moyenne': pourcentage_moyenne,
                    'moyenne_classe': moyenne_classe,
                    'intervalles_count': intervalles_count,
                    'pourcentages': pourcentages
                })
        
        context = {
            'classes': classes,
            'classes_noms': classes_noms,
            'trimestre': trimestre_selected,
            'trimestre_nom': trimestre_selected.periode_name,
            'annee_scolaire': annee_scolaire,
            'eleves': eleves_avec_moyenne,
            'matieres': matieres,
            'total_eleves': total_eleves,
            'moyenne_generale': moyenne_generale,
            'nombre_eleves_moyenne_sup_10': nombre_eleves_moyenne_sup_10,
            'pourcentage_reussite': (nombre_eleves_moyenne_sup_10 / total_eleves * 100) if total_eleves > 0 else 0,
            'total_hommes': total_hommes,
            'total_femmes': total_femmes,
            'distribution': distribution,
            'stats_matieres': stats_matieres,
            'current_year': datetime.now().year,
        }
    else:
        context = {
            'classes': classes,
            'classes_noms': classes_noms,
            'trimestre': trimestre_selected,
            'trimestre_nom': trimestre_selected.periode_name,
            'annee_scolaire': annee_scolaire,
            'total_eleves': 0,
            'error_message': "Aucune note enregistrée pour ce trimestre dans les classes sélectionnées",
        }
    
    return render(request, 'hod_template/statistiques_multiclasses.html', context)

# views.py - Ajoutez cette fonction pour le PDF multi-classes

def statistiques_multiclasses_pdf(request):
    """Générer un PDF avec les statistiques de plusieurs classes fusionnées"""
    classe_ids = request.GET.getlist('classe_ids')
    trimestre_id = request.GET.get('trimestre_id')
    
    if not classe_ids or not trimestre_id:
        return redirect('selection_multiclasses')
    
    trimestre_selected = get_object_or_404(Periode, pk=trimestre_id)
    annee_scolaire = SessionYearModel.get_current_session()
    
    # Récupérer toutes les classes sélectionnées
    classes = Classes.objects.filter(id__in=classe_ids)
    classes_noms = ", ".join([classe.classe_name for classe in classes])
    
    # Récupérer tous les élèves des classes sélectionnées
    eleves = Students.objects.filter(
        classe_id__in=classe_ids, 
        annee_scolaire=annee_scolaire
    )
    
    # Récupérer toutes les matières
    matieres = Matieres.objects.filter(classe_id__in=classe_ids).distinct().order_by("matiere_name")
    
    # Récupérer les moyennes pour chaque élève
    for eleve in eleves:
        moyenne_trimestre_obj = Moyenne.objects.filter(
            eleve=eleve,
            periode=trimestre_selected
        ).first()
        if moyenne_trimestre_obj:
            eleve.moyenne_trimestre = moyenne_trimestre_obj.moyenne
            eleve.rang_trimestre = moyenne_trimestre_obj.rang
        else:
            eleve.moyenne_trimestre = None
            eleve.rang_trimestre = None
    
    # Filtrer les élèves avec moyenne
    eleves_avec_moyenne = [e for e in eleves if e.moyenne_trimestre is not None]
    total_eleves = len(eleves_avec_moyenne)
    
    # Calculer les statistiques générales
    if total_eleves > 0:
        moyennes_list = [e.moyenne_trimestre for e in eleves_avec_moyenne if e.moyenne_trimestre is not None]
        moyenne_generale = sum(moyennes_list) / len(moyennes_list) if moyennes_list else 0
        nombre_eleves_moyenne_sup_10 = len([e for e in eleves_avec_moyenne if e.moyenne_trimestre >= 10])
        
        # Statistiques par sexe
        eleves_hommes = [e for e in eleves_avec_moyenne if e.gender == 'M']
        eleves_femmes = [e for e in eleves_avec_moyenne if e.gender == 'F']
        
        total_hommes = len(eleves_hommes)
        total_femmes = len(eleves_femmes)
        
        # Distribution des notes
        intervalles = [
            {"min": 0, "max": 6, "label": "[0-6["},
            {"min": 6, "max": 8, "label": "[6-8["},
            {"min": 8, "max": 10, "label": "[8-10["},
            {"min": 10, "max": 12, "label": "[10-12["},
            {"min": 12, "max": 14, "label": "[12-14["},
            {"min": 14, "max": 16, "label": "[14-16["},
            {"min": 16, "max": 18, "label": "[16-18["},
            {"min": 18, "max": 20, "label": "[18-20]"},
        ]
        
        # Calcul pour chaque intervalle
        intervalle_data = []
        for intervalle in intervalles:
            if intervalle["max"] == 20:
                count = len([e for e in eleves_avec_moyenne if e.moyenne_trimestre >= intervalle["min"] and e.moyenne_trimestre <= intervalle["max"]])
            else:
                count = len([e for e in eleves_avec_moyenne if e.moyenne_trimestre >= intervalle["min"] and e.moyenne_trimestre < intervalle["max"]])
            
            # Par sexe
            count_hommes = len([e for e in eleves_hommes if e.moyenne_trimestre >= intervalle["min"] and e.moyenne_trimestre < intervalle["max"]]) if intervalle["max"] != 20 else len([e for e in eleves_hommes if e.moyenne_trimestre >= intervalle["min"] and e.moyenne_trimestre <= intervalle["max"]])
            count_femmes = len([e for e in eleves_femmes if e.moyenne_trimestre >= intervalle["min"] and e.moyenne_trimestre < intervalle["max"]]) if intervalle["max"] != 20 else len([e for e in eleves_femmes if e.moyenne_trimestre >= intervalle["min"] and e.moyenne_trimestre <= intervalle["max"]])
            
            intervalle_data.append({
                'label': intervalle['label'],
                'count': count,
                'percentage': (count / total_eleves * 100) if total_eleves > 0 else 0,
                'count_hommes': count_hommes,
                'percentage_hommes': (count_hommes / total_hommes * 100) if total_hommes > 0 else 0,
                'count_femmes': count_femmes,
                'percentage_femmes': (count_femmes / total_femmes * 100) if total_femmes > 0 else 0,
            })
        
        # Statistiques par matière
        stats_matieres = []
        for matiere in matieres:
            notes_matiere = Note.objects.filter(
                matiere=matiere,
                trimestre=trimestre_selected,
                eleve__in=eleves
            )
            
            if notes_matiere.exists():
                effectif = notes_matiere.count()
                stats_matieres.append({
                    'matiere': matiere.matiere_name,
                    'effectif': effectif,
                    'moyenne': notes_matiere.aggregate(Avg('moyenne_matiere'))['moyenne_matiere__avg'] or 0,
                    'min': notes_matiere.aggregate(Min('moyenne_matiere'))['moyenne_matiere__min'] or 0,
                    'max': notes_matiere.aggregate(Max('moyenne_matiere'))['moyenne_matiere__max'] or 0,
                    'reussite': notes_matiere.filter(moyenne_matiere__gte=10).count(),
                    'pourcentage_reussite': (notes_matiere.filter(moyenne_matiere__gte=10).count() / effectif * 100) if effectif > 0 else 0,
                    'intervalles': [
                        notes_matiere.filter(moyenne_matiere__gte=0, moyenne_matiere__lt=6).count(),
                        notes_matiere.filter(moyenne_matiere__gte=6, moyenne_matiere__lt=10).count(),
                        notes_matiere.filter(moyenne_matiere__gte=10, moyenne_matiere__lt=15).count(),
                        notes_matiere.filter(moyenne_matiere__gte=15).count()
                    ],
                    'pourcentages': [
                        (notes_matiere.filter(moyenne_matiere__gte=0, moyenne_matiere__lt=6).count() / effectif * 100) if effectif > 0 else 0,
                        (notes_matiere.filter(moyenne_matiere__gte=6, moyenne_matiere__lt=10).count() / effectif * 100) if effectif > 0 else 0,
                        (notes_matiere.filter(moyenne_matiere__gte=10, moyenne_matiere__lt=15).count() / effectif * 100) if effectif > 0 else 0,
                        (notes_matiere.filter(moyenne_matiere__gte=15).count() / effectif * 100) if effectif > 0 else 0
                    ]
                })
    
    # Génération du PDF
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(letter), topMargin=20, bottomMargin=20)
    elements = []
    
    # Styles
    styles = getSampleStyleSheet()
    heading_style = styles['Heading1']
    heading_style.alignment = 1
    elements.append(Paragraph("LYCÉE DE BLITTA", heading_style))
    
    title_style = styles['Heading2']
    title_style.alignment = 1
    elements.append(Paragraph(f"STATISTIQUES GROUPÉES", title_style))
    elements.append(Paragraph(f"Classes : {classes_noms}", title_style))
    elements.append(Paragraph(f"Période : {trimestre_selected.periode_name} - Année scolaire : {annee_scolaire.nom}", title_style))
    elements.append(Paragraph("", styles['Normal']))
    
    # Informations générales
    info_style = styles['Heading3']
    info_style.alignment = 0
    elements.append(Paragraph(f"Effectif total : {total_eleves} élèves", info_style))
    elements.append(Paragraph(f"Moyenne générale : {moyenne_generale:.2f}", info_style))
    elements.append(Paragraph(f"Taux de réussite : {(nombre_eleves_moyenne_sup_10 / total_eleves * 100):.1f}%", info_style))
    elements.append(Paragraph("", styles['Normal']))
    
    # Tableau de distribution
    elements.append(Paragraph("Distribution des notes", styles['Heading2']))
    
    table_data = [['#', 'Intervalle', 'Nbre élèves', 'Pourcentage', 'Garçons', '% Garçons', 'Filles', '% Filles']]
    for i, data in enumerate(intervalle_data, 1):
        table_data.append([
            str(i),
            data['label'],
            str(data['count']),
            f"{data['percentage']:.1f}%",
            str(data['count_hommes']),
            f"{data['percentage_hommes']:.1f}%",
            str(data['count_femmes']),
            f"{data['percentage_femmes']:.1f}%"
        ])
    
    table = Table(table_data, repeatRows=1)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.gray),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 11),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
        ('BACKGROUND', (0, 1), (-1, -1), colors.white),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTSIZE', (0, 0), (-1, -1), 9)
    ]))
    elements.append(table)
    elements.append(Paragraph("", styles['Normal']))
    
    # Tableau par matière
    elements.append(Paragraph("Statistiques par matière", styles['Heading2']))
    
    matiere_table_data = [['Matière', 'Effectif', 'Moyenne', 'Min', 'Max', 'Réussite', '% Réussite', '[0-6[', '%', '[6-10[', '%', '[10-15[', '%', '[15-20]', '%']]
    
    for stats in stats_matieres:
        matiere_table_data.append([
            stats['matiere'],
            str(stats['effectif']),
            f"{stats['moyenne']:.2f}",
            f"{stats['min']:.2f}",
            f"{stats['max']:.2f}",
            str(stats['reussite']),
            f"{stats['pourcentage_reussite']:.1f}%",
            str(stats['intervalles'][0]),
            f"{stats['pourcentages'][0]:.1f}%",
            str(stats['intervalles'][1]),
            f"{stats['pourcentages'][1]:.1f}%",
            str(stats['intervalles'][2]),
            f"{stats['pourcentages'][2]:.1f}%",
            str(stats['intervalles'][3]),
            f"{stats['pourcentages'][3]:.1f}%"
        ])
    
    matiere_table = Table(matiere_table_data, repeatRows=1)
    matiere_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.gray),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
        ('BACKGROUND', (0, 1), (-1, -1), colors.white),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTSIZE', (0, 0), (-1, -1), 8)
    ]))
    elements.append(matiere_table)
    
    # Construction du PDF
    doc.build(elements)
    
    pdf = buffer.getvalue()
    buffer.close()
    
    response = HttpResponse(pdf, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="Statistiques_groupes_{classes_noms}_{trimestre_selected.periode_name}.pdf"'
    return response

import os
import zipfile
import json
from datetime import datetime
from django.conf import settings
from django.http import HttpResponse, JsonResponse, FileResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db import transaction
from django.core.files import File
from io import BytesIO, StringIO
import csv
from django.db.models import Q, Count

def promotion_dashboard(request):
    """Tableau de bord des promotions"""
    annees = SessionYearModel.objects.all().order_by('-session_start_year')
    classes = Classes.objects.all()
    current_year = SessionYearModel.get_current_session()
    
    # Statistiques
    stats = {}
    if current_year:
        stats = {
            'total_eleves': Students.objects.filter(annee_scolaire=current_year).count(),
            'total_classes': Classes.objects.filter(students__annee_scolaire=current_year).distinct().count(),
            'notes_count': Note.objects.filter(trimestre__annee_scolaire=current_year).count(),
            'moyennes_count': Moyenne.objects.filter(periode__annee_scolaire=current_year).count(),
        }
    
    context = {
        'annees': annees,
        'classes': classes,
        'current_year': current_year,
        'stats': stats,
    }
    return render(request, 'hod_template/promotion_dashboard.html', context)

def promotion_planning_view(request):
    """Planning des promotions par classe"""
    current_year = SessionYearModel.get_current_session()
    
    if not current_year:
        messages.error(request, "Aucune année scolaire en cours")
        return redirect('promotion_dashboard')
    
    # Récupérer les classes avec leurs élèves
    classes = Classes.objects.filter(
        students__annee_scolaire=current_year
    ).distinct().prefetch_related(
        'students'
    ).annotate(
        nb_eleves=Count('students', filter=Q(students__annee_scolaire=current_year))
    ).order_by('classe_name')
    
    # Récupérer toutes les classes disponibles pour la promotion
    classes_disponibles = Classes.objects.all().order_by('classe_name')
    
    context = {
        'current_year': current_year,
        'classes': classes,
        'classes_disponibles': classes_disponibles,
    }
    return render(request, 'hod_template/promotion_planning.html', context)

def get_eleves_classe(request):
    """API pour récupérer les élèves d'une classe"""
    classe_id = request.GET.get('classe_id')
    annee_id = request.GET.get('annee_id')
    
    if not classe_id or not annee_id:
        return JsonResponse({'error': 'Paramètres manquants'}, status=400)
    
    classe = get_object_or_404(Classes, pk=classe_id)
    annee = get_object_or_404(SessionYearModel, pk=annee_id)
    
    eleves = Students.objects.filter(
        classe_id=classe,
        annee_scolaire=annee
    ).select_related('admin').order_by('admin__last_name', 'admin__first_name')
    
    eleves_data = []
    for eleve in eleves:
        eleves_data.append({
            'id': eleve.id,
            'nom': f"{eleve.admin.last_name} {eleve.admin.first_name}",
            'matricule': eleve.numero_matricule,
            'genre': eleve.gender,
            'classe_actuelle': classe.classe_name,
        })
    
    return JsonResponse({'eleves': eleves_data})

def sauvegarder_promotion(request):
    """Sauvegarde les choix de promotion"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            classe_id = data.get('classe_id')
            annee_id = data.get('annee_id')
            promotions = data.get('promotions', [])
            
            # Sauvegarder en session
            request.session['promotions_temp'] = {
                'classe_id': classe_id,
                'annee_id': annee_id,
                'promotions': promotions,
                'timestamp': datetime.now().isoformat()
            }
            
            return JsonResponse({
                'success': True,
                'message': f'{len(promotions)} promotions sauvegardées',
                'count': len(promotions)
            })
            
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)
    
    return JsonResponse({'error': 'Méthode non autorisée'}, status=405)

def download_backup_database(request):
    """Télécharger une sauvegarde de la base de données"""
    try:
        # Chemin vers la base de données SQLite
        db_path = settings.DATABASES['default']['NAME']
        
        # Créer un fichier zip
        zip_buffer = BytesIO()
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            # Ajouter la base de données
            zip_file.write(db_path, os.path.basename(db_path))
            
            # Ajouter un fichier de métadonnées
            metadata = {
                'date_backup': datetime.now().isoformat(),
                'nombre_eleves': Students.objects.count(),
                'nombre_notes': Note.objects.count(),
                'nombre_classes': Classes.objects.count(),
            }
            
            metadata_str = json.dumps(metadata, indent=2, ensure_ascii=False)
            zip_file.writestr('metadata.json', metadata_str)
        
        zip_buffer.seek(0)
        
        # Nom du fichier avec timestamp
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'backup_database_{timestamp}.zip'
        
        response = HttpResponse(zip_buffer, content_type='application/zip')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        response['X-File-Size'] = str(zip_buffer.tell())
        
        messages.success(request, f"Sauvegarde téléchargée : {filename}")
        return response
        
    except Exception as e:
        messages.error(request, f"Erreur lors de la sauvegarde : {str(e)}")
        return redirect('promotion_dashboard')

def generer_rapport_promotion(request):
    """Générer un rapport CSV des promotions"""
    if 'promotions_temp' not in request.session:
        messages.error(request, "Aucune donnée de promotion sauvegardée")
        return redirect('promotion_planning')
    
    data = request.session['promotions_temp']
    
    # Créer un CSV en mémoire
    csv_buffer = StringIO()
    writer = csv.writer(csv_buffer)
    
    # En-têtes
    writer.writerow(['Nom', 'Matricule', 'Classe actuelle', 'Nouvelle classe', 'Opération'])
    
    # Données
    for promo in data['promotions']:
        writer.writerow([
            promo['nom'],
            promo['matricule'],
            promo['classe_actuelle'],
            promo['nouvelle_classe'],
            promo.get('operation', 'promotion')
        ])
    
    csv_buffer.seek(0)
    
    # Créer la réponse
    response = HttpResponse(csv_buffer, content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="plan_promotion.csv"'
    
    return response

@transaction.atomic
def executer_promotion1(request):
    """Exécuter les promotions sauvegardées"""
    if request.method != 'POST':
        messages.error(request, "Méthode non autorisée")
        return redirect('promotion_planning')
    
    if 'promotions_temp' not in request.session:
        messages.error(request, "Aucune promotion à exécuter")
        return redirect('promotion_planning')
    
    data = request.session['promotions_temp']
    
    try:
        # Récupérer l'année en cours et la nouvelle année
        ancienne_annee = get_object_or_404(SessionYearModel, pk=data['annee_id'])
        
        # Créer ou récupérer la nouvelle année scolaire
        try:
            # Extraire l'année de l'année scolaire actuelle (format "2024-2025")
            annee_debut = int(ancienne_annee.nom.split('-')[0])
            nouvelle_annee_nom = f"{annee_debut + 1}-{annee_debut + 2}"
            
            nouvelle_annee, created = SessionYearModel.objects.get_or_create(
                nom=nouvelle_annee_nom,
                defaults={
                    'session_start_year': f"{annee_debut + 1}-09-01",
                    'session_end_year': f"{annee_debut + 2}-07-31",
                    'is_complete': False
                }
            )
            
            if created:
                messages.info(request, f"Nouvelle année scolaire créée : {nouvelle_annee_nom}")
        
        except (ValueError, IndexError):
            # Si le format n'est pas bon, créer une année par défaut
            nouvelle_annee = SessionYearModel.objects.create(
                nom=f"Nouvelle Année {datetime.now().year}",
                session_start_year=datetime.now().date(),
                session_end_year=datetime.now().replace(year=datetime.now().year + 1).date(),
                is_complete=False
            )
        
        # Compteurs
        stats = {
            'promus': 0,
            'redoublants': 0,
            'erreurs': 0,
            'notes_supprimees': 0
        }
        
        # Exécuter chaque promotion
        historiques = []
        for promo_data in data['promotions']:
            try:
                eleve = get_object_or_404(Students, pk=promo_data['eleve_id'])
                
                # Sauvegarder l'ancien état
                ancienne_classe = eleve.classe_id
                ancienne_annee_scolaire = eleve.annee_scolaire
                
                # Mettre à jour l'élève
                nouvelle_classe = get_object_or_404(Classes, pk=promo_data['nouvelle_classe_id'])
                
                eleve.classe_id = nouvelle_classe
                eleve.annee_scolaire = nouvelle_annee
                eleve.save()
                
                # Compter les notes supprimées pour cet élève
                notes_count = Note.objects.filter(
                    eleve=eleve,
                    trimestre__annee_scolaire=ancienne_annee
                ).count()
                
                # Supprimer les notes de l'année précédente
                notes_supprimees = Note.objects.filter(
                    eleve=eleve,
                    trimestre__annee_scolaire=ancienne_annee
                ).delete()
                
                # Supprimer les moyennes de l'année précédente
                Moyenne.objects.filter(
                    eleve=eleve,
                    periode__annee_scolaire=ancienne_annee
                ).delete()
                
                stats['notes_supprimees'] += notes_count
                
                # Créer l'historique
                historique = PromotionHistorique(
                    student=eleve,
                    ancienne_classe=ancienne_classe,
                    nouvelle_classe=nouvelle_classe,
                    ancienne_annee=ancienne_annee,
                    nouvelle_annee=nouvelle_annee,
                    operation=promo_data.get('operation', 'promotion'),
                    notes_supprimees=notes_count
                )
                historiques.append(historique)
                
                # Mettre à jour les compteurs
                if promo_data.get('operation') == 'redoublement':
                    stats['redoublants'] += 1
                else:
                    stats['promus'] += 1
                    
            except Exception as e:
                stats['erreurs'] += 1
                print(f"Erreur promotion élève {promo_data.get('eleve_id')}: {e}")
                continue
        
        # Sauvegarder tous les historiques
        PromotionHistorique.objects.bulk_create(historiques)
        
        # Marquer l'ancienne année comme terminée
        ancienne_annee.is_complete = True
        ancienne_annee.save()
        
        # Créer une archive
        archive = ArchiveAnnee.objects.create(
            annee_scolaire=ancienne_annee,
            notes_supprimees=stats['notes_supprimees'],
            eleves_promus=stats['promus'],
            eleves_redoublants=stats['redoublants']
        )
        
        # Nettoyer la session
        del request.session['promotions_temp']
        
        # Message de succès
        messages.success(
            request,
            f"✅ Promotion terminée avec succès !\n"
            f"• {stats['promus']} élèves promus\n"
            f"• {stats['redoublants']} redoublants\n"
            f"• {stats['notes_supprimees']} notes supprimées\n"
            f"• {stats['erreurs']} erreurs\n"
            f"• Nouvelle année : {nouvelle_annee.nom}"
        )
        
        return redirect('promotion_dashboard')
        
    except Exception as e:
        transaction.set_rollback(True)
        messages.error(request, f"❌ Erreur lors de la promotion : {str(e)}")
        return redirect('promotion_planning')


from django.db import transaction
from django.shortcuts import get_object_or_404, redirect
from django.contrib import messages

@transaction.atomic
def executer_promotion(request):
    """Exécuter les promotions : changement de classe uniquement + purge des données scolaires"""
    
    if request.method != 'POST':
        messages.error(request, "Méthode non autorisée")
        return redirect('promotion_planning')

    if 'promotions_temp' not in request.session:
        messages.error(request, "Aucune promotion à exécuter")
        return redirect('promotion_planning')

    data = request.session['promotions_temp']

    # Compteurs
    stats = {
        'promus': 0,
        'redoublants': 0,
        'erreurs': 0,
        'notes_supprimees': 0,
    }

    historiques = []

    try:
        for promo_data in data['promotions']:
            try:
                eleve = get_object_or_404(Students, pk=promo_data['eleve_id'])
                nouvelle_classe = get_object_or_404(
                    Classes, pk=promo_data['nouvelle_classe_id']
                )

                # Sauvegarde de l'état précédent
                ancienne_classe = eleve.classe_id
                annee_scolaire = eleve.annee_scolaire

                # 🔁 PROMOTION = changement de classe uniquement
                eleve.classe_id = nouvelle_classe
                eleve.save(update_fields=['classe_id'])

                # 🧹 SUPPRESSION DES DONNÉES SCOLAIRES DE L'ÉLÈVE
                notes_qs = Note.objects.filter(eleve=eleve)
                notes_count = notes_qs.count()
                notes_qs.delete()

                Moyenne.objects.filter(eleve=eleve).delete()
                RangMatiere.objects.filter(eleve=eleve).delete()
                StatsClasseTrimestre.objects.filter(classe=ancienne_classe).delete()

                stats['notes_supprimees'] += notes_count

                # 📜 Historique interne (optionnel mais recommandé)
                historiques.append(
                    PromotionHistorique(
                        student=eleve,
                        ancienne_classe=ancienne_classe,
                        nouvelle_classe=nouvelle_classe,
                        ancienne_annee=annee_scolaire,
                        nouvelle_annee=annee_scolaire,  # inchangée volontairement
                        operation=promo_data.get('operation', 'promotion'),
                        notes_supprimees=notes_count
                    )
                )

                # Compteurs
                if promo_data.get('operation') == 'redoublement':
                    stats['redoublants'] += 1
                else:
                    stats['promus'] += 1

            except Exception as e:
                stats['erreurs'] += 1
                print(f"Erreur promotion élève {promo_data.get('eleve_id')} : {e}")

        # Sauvegarde groupée des historiques
        if historiques:
            PromotionHistorique.objects.bulk_create(historiques)

        # Nettoyage de la session
        del request.session['promotions_temp']

        messages.success(
            request,
            f"✅ Promotion terminée avec succès !\n"
            f"• {stats['promus']} élèves promus\n"
            f"• {stats['redoublants']} redoublants\n"
            f"• {stats['notes_supprimees']} notes supprimées\n"
            f"• {stats['erreurs']} erreurs"
        )

        return redirect('promotion_dashboard')

    except Exception as e:
        transaction.set_rollback(True)
        messages.error(request, f"❌ Erreur lors de la promotion : {str(e)}")
        return redirect('promotion_planning')




def voir_historique_promotions(request):
    """Voir l'historique des promotions"""
    historiques = PromotionHistorique.objects.all().select_related(
        'student__admin',
        'ancienne_classe',
        'nouvelle_classe',
        'ancienne_annee',
        'nouvelle_annee'
    ).order_by('-date_promotion')
    
    archives = ArchiveAnnee.objects.all().select_related('annee_scolaire').order_by('-date_archivage')
    
    context = {
        'historiques': historiques,
        'archives': archives,
    }
    return render(request, 'hod_template/historique_promotions.html', context)

def download_archive_rapport(request, archive_id):
    """Télécharger le rapport d'une archive"""
    archive = get_object_or_404(ArchiveAnnee, pk=archive_id)
    
    # Générer un rapport détaillé
    historiques = PromotionHistorique.objects.filter(
        ancienne_annee=archive.annee_scolaire
    ).select_related('student__admin', 'ancienne_classe', 'nouvelle_classe')
    
    # Créer un CSV
    csv_buffer = StringIO()
    writer = csv.writer(csv_buffer)
    
    writer.writerow(['Archive', archive.annee_scolaire.nom])
    writer.writerow(['Date', archive.date_archivage.strftime('%d/%m/%Y %H:%M')])
    writer.writerow(['Notes supprimées', archive.notes_supprimees])
    writer.writerow(['Élèves promus', archive.eleves_promus])
    writer.writerow(['Redoublants', archive.eleves_redoublants])
    writer.writerow([])
    writer.writerow(['Détail des promotions:'])
    writer.writerow(['Nom', 'Matricule', 'Ancienne classe', 'Nouvelle classe', 'Opération', 'Date'])
    
    for hist in historiques:
        writer.writerow([
            f"{hist.student.admin.last_name} {hist.student.admin.first_name}",
            hist.student.numero_matricule,
            hist.ancienne_classe.classe_name if hist.ancienne_classe else 'N/A',
            hist.nouvelle_classe.classe_name if hist.nouvelle_classe else 'N/A',
            hist.operation,
            hist.date_promotion.strftime('%d/%m/%Y %H:%M')
        ])
    
    csv_buffer.seek(0)
    
    response = HttpResponse(csv_buffer, content_type='text/csv')
    filename = f"rapport_archive_{archive.annee_scolaire.nom}.csv".replace('/', '_')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    
    return response

def annuler_derniere_promotion(request):
    """Annuler la dernière promotion (pour les tests)"""
    if request.method == 'POST':
        try:
            # Récupérer la dernière archive
            derniere_archive = ArchiveAnnee.objects.order_by('-date_archivage').first()
            
            if not derniere_archive:
                messages.error(request, "Aucune archive trouvée")
                return redirect('promotion_dashboard')
            
            # Récupérer les historiques
            historiques = PromotionHistorique.objects.filter(
                ancienne_annee=derniere_archive.annee_scolaire
            )
            
            # Restaurer chaque élève
            for hist in historiques:
                try:
                    eleve = hist.student
                    eleve.classe_id = hist.ancienne_classe
                    eleve.annee_scolaire = hist.ancienne_annee
                    eleve.save()
                except Exception:
                    continue
            
            # Supprimer l'archive et les historiques
            annee_scolaire = derniere_archive.annee_scolaire
            annee_scolaire.is_complete = False
            annee_scolaire.save()
            
            historiques.delete()
            derniere_archive.delete()
            
            messages.success(request, f"Promotion de {annee_scolaire.nom} annulée avec succès")
            
        except Exception as e:
            messages.error(request, f"Erreur lors de l'annulation : {str(e)}")
        
        return redirect('promotion_dashboard')
    
    messages.error(request, "Méthode non autorisée")
    return redirect('promotion_dashboard')