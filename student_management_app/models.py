from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models import Avg, Sum, Count
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator
import qrcode
from io import BytesIO
from django.core.files import File
from decimal import Decimal
import os

# Create your models here. statistique

from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator

class Etablissement(models.Model):
    """
    Identité de l'établissement (nom, logo, en-têtes des documents...).
    Une seule ligne est utilisée : voir Etablissement.get_solo().
    Tout se modifie depuis l'interface : menu « Configuration ».
    """
    # Informations ministère
    ministere = models.CharField(
        max_length=200,
        default="MINISTERE DE L'EDUCATION NATIONALE"
    )
    direction_regionale = models.CharField(
        max_length=200,
        default="DIRECTION REGIONALE DE L'EDUCATION",
        blank=True,
    )
    inspection = models.CharField(
        max_length=200,
        default="INSPECTION DE L'ENSEIGNEMENT SECONDAIRE GENERAL",
        blank=True,
    )

    # Informations établissement
    nom_etablissement = models.CharField(
        "Nom de l'établissement",
        max_length=100,
        default="MON ÉTABLISSEMENT"
    )
    ville = models.CharField(
        "Ville",
        max_length=100,
        blank=True,
        default="",
        help_text="Utilisée pour « Fait à ..., le ... » sur les documents",
    )
    devise = models.CharField(
        max_length=100,
        default="Travail - Liberté - Patrie"
    )
    republique = models.CharField(
        max_length=100,
        default="REPUBLIQUE TOGOLAISE"
    )

    # Coordonnées
    email = models.EmailField(blank=True, default="")
    telephone = models.CharField(max_length=20, blank=True)
    adresse = models.TextField(blank=True)

    # Fichiers (facultatifs : un logo neutre est utilisé à défaut)
    logo = models.ImageField(
        upload_to='etablissement/logos/',
        blank=True,
        default='',
    )
    background_image = models.ImageField(
        "Image de fond des documents",
        upload_to='etablissement/backgrounds/',
        blank=True,
        default='',
        help_text="Facultatif : le logo est utilisé à défaut",
    )

    # Paramètres visuels
    couleur_principale = models.CharField(
        max_length=7,
        default='#008000',
        help_text="Code couleur hexadécimal (ex: #008000)"
    )
    opacite_background = models.FloatField(
        default=0.9,
        validators=[MinValueValidator(0.1), MaxValueValidator(1.0)]
    )
    texte_filigrane = models.CharField(
        max_length=100,
        blank=True,
        default=""
    )

    # Dates
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Logo neutre utilisé quand aucun logo n'a été téléversé (fichier statique)
    LOGO_PAR_DEFAUT = 'dist/img/RT.png'

    class Meta:
        verbose_name = "Établissement"
        verbose_name_plural = "Établissements"

    def __str__(self):
        return self.nom_etablissement

    @classmethod
    def get_solo(cls):
        """Retourne l'établissement configuré (le crée avec les valeurs par défaut s'il n'existe pas)."""
        etablissement = cls.objects.order_by('id').first()
        if etablissement is None:
            etablissement = cls.objects.create()
        return etablissement

    @staticmethod
    def _chemin_fichier(champ):
        try:
            if champ and champ.name:
                chemin = champ.path
                if os.path.exists(chemin):
                    return chemin
        except Exception:
            pass
        return None

    @property
    def logo_path(self):
        """Chemin disque du logo (pour ReportLab), avec repli sur le logo neutre."""
        from django.contrib.staticfiles import finders
        return self._chemin_fichier(self.logo) or finders.find(self.LOGO_PAR_DEFAUT)

    @property
    def background_path(self):
        """Chemin disque de l'image de fond des documents (repli : logo)."""
        return self._chemin_fichier(self.background_image) or self.logo_path

    @property
    def a_un_logo(self):
        return self._chemin_fichier(self.logo) is not None

    @property
    def ville_affichage(self):
        return (self.ville or "").strip().upper()

    def fait_a(self, date_texte):
        """« BLITTA, le 12-Jan-2026 » (ou « Le 12-Jan-2026 » si la ville n'est pas renseignée)."""
        if self.ville_affichage:
            return f"{self.ville_affichage}, le {date_texte}"
        return f"Le {date_texte}"

    @property
    def couleur_rgb(self):
        try:
            h = (self.couleur_principale or '').lstrip('#')
            return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
        except (ValueError, IndexError):
            return (0.1, 0.8, 0.1)


class ParametreDocument(models.Model):
    TYPE_DOCUMENT = [
        ('BULLETIN', 'Bulletin de notes'),
        ('CERTIFICAT', 'Certificat'),
        ('ATTESTATION', 'Attestation'),
        ('AUTRE', 'Autre document'),
    ]
    
    nom = models.CharField(max_length=100)
    type_document = models.CharField(max_length=20, choices=TYPE_DOCUMENT)
    etablissement = models.ForeignKey(Etablissement, on_delete=models.CASCADE)
    entete_active = models.BooleanField(default=True)
    pied_page_active = models.BooleanField(default=True)
    filigrane_active = models.BooleanField(default=True)
    
    # Marges
    marge_haut = models.FloatField(default=1.0)  # en pouces
    marge_bas = models.FloatField(default=1.0)
    marge_gauche = models.FloatField(default=1.0)
    marge_droite = models.FloatField(default=1.0)
    
    class Meta:
        verbose_name = "Paramètre de document"
        verbose_name_plural = "Paramètres de documents"
    
    def __str__(self):
        return f"{self.nom} - {self.get_type_document_display()}"
    
class SessionYearModel(models.Model):
    id=models.AutoField(primary_key=True)
    session_start_year=models.DateField()
    session_end_year=models.DateField()
    nom = models.CharField(max_length=100)
    is_complete = models.BooleanField(null=True, blank=True, default=False)  # Champ pour indiquer la fin de l'année scolaire
    
    objects=models.Manager()

    def __str__(self):
        status = " (CLÔTURÉ)" if self.is_complete else ""
        return f"{self.nom}{status}"

    @classmethod
    def get_current_session(cls):
        return cls.objects.filter(is_complete=False).order_by('session_start_year').first()
    

    # Méthode pour récupérer les périodes associées à cette année scolaire
    def get_periodes(self):
        return self.periodes.all()

class Periode(models.Model):
    CHOICES = [
        ('1er Trimestre', '1er Trimestre'), 
        ('2ème Trimestre', '2ème Trimestre'), 
        ('3ème Trimestre', '3ème Trimestre'), 
        ('1er Semestre', '1er Semestre'),
        ('2ème Semestre', '2ème Semestre'),
    ]
    periode_name = models.CharField(max_length=100, choices=CHOICES)
    annee_scolaire = models.ForeignKey('SessionYearModel', on_delete=models.CASCADE, related_name='periodes')
    is_complete = models.BooleanField(default=False)

    @property
    def est_cloture_annuelle(self):
        """Détermine si cette période doit déclencher le calcul annuel"""
        return self.periode_name in ['3ème Trimestre', '2ème Semestre']

    def __str__(self):
        return f"{self.periode_name} ({self.annee_scolaire})"

class CustomUser(AbstractUser):
    user_type_data=(
        (1,"HOD"),
        (2,"Professeurs"),
        (3,"Students"), 
        (4,"Econome"), 
        (5,"Secretaire"), 
        (6,"Surveillant"), 
        (7,"Biblioteque"),
        (8,"Cantine"), 
        (9,"Medecine"),
        )
    user_type=models.CharField(default=1,choices=user_type_data,max_length=20)

class AdminHOD(models.Model):
    id=models.AutoField(primary_key=True)
    admin=models.OneToOneField(CustomUser,on_delete=models.CASCADE)
    created_at=models.DateTimeField(auto_now_add=True)
    updated_at=models.DateTimeField(auto_now_add=True)
    objects=models.Manager()

class Professeurs(models.Model):
    id=models.AutoField(primary_key=True)
    admin=models.OneToOneField(CustomUser,on_delete=models.CASCADE, related_name="professeurs")
    address=models.TextField()
    created_at=models.DateTimeField(auto_now_add=True)
    updated_at=models.DateTimeField(auto_now_add=True)
    fcm_token=models.TextField(default="")
    objects=models.Manager()
    
    def nombre_eleves_enseignes(self):
        # Utilisez l'agrégation pour obtenir le nombre total d'élèves
        return self.matieres_enseignees().annotate(total_students=Count('classe_id__students')).aggregate(Sum('total_students'))['total_students__sum'] or 0

    def matieres_enseignees(self):
        return self.matieres.all()

class Economes(models.Model):
    id=models.AutoField(primary_key=True)
    admin=models.OneToOneField(CustomUser,on_delete=models.CASCADE)
    address=models.TextField()
    created_at=models.DateTimeField(auto_now_add=True)
    updated_at=models.DateTimeField(auto_now_add=True)
    fcm_token=models.TextField(default="")
    objects=models.Manager()
    



class Secretaire(models.Model):
    id=models.AutoField(primary_key=True)
    admin=models.OneToOneField(CustomUser,on_delete=models.CASCADE, related_name="secretaires")
    address=models.TextField()
    created_at=models.DateTimeField(auto_now_add=True)
    updated_at=models.DateTimeField(auto_now_add=True)
    fcm_token=models.TextField(default="")
    objects=models.Manager()
    

class Bibliotheque(models.Model):
    id=models.AutoField(primary_key=True)
    admin=models.OneToOneField(CustomUser,on_delete=models.CASCADE)
    address=models.TextField()
    created_at=models.DateTimeField(auto_now_add=True)
    updated_at=models.DateTimeField(auto_now_add=True)
    fcm_token=models.TextField(default="")
    objects=models.Manager()
    
    def nombre_eleves_enseignes(self):
        # Utilisez l'agrégation pour obtenir le nombre total d'élèves
        return self.matieres_enseignees().annotate(total_students=Count('classe_id__students')).aggregate(Sum('total_students'))['total_students__sum'] or 0

    def matieres_enseignees(self):
        return self.matieres.all()

class Surveillant(models.Model):
    id=models.AutoField(primary_key=True)
    admin=models.OneToOneField(CustomUser,on_delete=models.CASCADE)
    address=models.TextField()
    created_at=models.DateTimeField(auto_now_add=True)
    updated_at=models.DateTimeField(auto_now_add=True)
    fcm_token=models.TextField(default="")
    objects=models.Manager()
    
    def nombre_eleves_enseignes(self):
        # Utilisez l'agrégation pour obtenir le nombre total d'élèves
        return self.matieres_enseignees().annotate(total_students=Count('classe_id__students')).aggregate(Sum('total_students'))['total_students__sum'] or 0

    def matieres_enseignees(self):
        return self.matieres.all()

class Cycles(models.Model):
    cycle_name = models.CharField(max_length=50)

class Classes(models.Model):
    id=models.AutoField(primary_key=True)
    classe_name=models.CharField(max_length=255)
    titulaire = models.ForeignKey('Professeurs', on_delete=models.SET_NULL, null=True, related_name='classes')
    #cycle = models.ForeignKey('Cycles', on_delete=models.SET_NULL, null=True, related_name='classes')
    
    
    created_at=models.DateTimeField(auto_now_add=True)
    updated_at=models.DateTimeField(auto_now_add=True)
    objects=models.Manager()

    def __str__(self):
        return self.classe_name

class CategorieMatiere(models.Model):
    nom = models.CharField(max_length=100)
    
class Matieres(models.Model):
    id=models.AutoField(primary_key=True)
    matiere_name=models.CharField(max_length=255)
    classe_id=models.ForeignKey(Classes,on_delete=models.CASCADE,default=1)
    professeur_id=models.ForeignKey('Professeurs', on_delete=models.SET_NULL, null=True, related_name='matieres',default=1)
    coefficient = models.DecimalField(max_digits=5, decimal_places=2, null=True)
    categorie = models.ForeignKey('CategorieMatiere', on_delete=models.SET_NULL, null=True, related_name='matieres')
    
    created_at=models.DateTimeField(auto_now_add=True)
    updated_at=models.DateTimeField(auto_now_add=True)
    objects=models.Manager()

class Students(models.Model):
    id=models.AutoField(primary_key=True)
    admin=models.OneToOneField(CustomUser,on_delete=models.CASCADE, related_name="students")
    numero_matricule = models.CharField(max_length=50)
    gender=models.CharField(max_length=255)
    statut = models.CharField(max_length=50, null=True, blank=True)
    profile_pic = models.FileField(upload_to='profile_pics/', null=True, blank=True)
    address=models.TextField()
    date_naissance = models.DateField()
    contact_parent = models.CharField(max_length=100, null=True, blank=True)
    
    # Champ pour l'aptitude au sport
    aptitude_sport = models.CharField(max_length=10)
    
    classe_id=models.ForeignKey('Classes', on_delete=models.CASCADE, related_name='students', default=1)
    
    annee_scolaire = models.ForeignKey('SessionYearModel', on_delete=models.CASCADE, related_name='students')
    
    created_at=models.DateTimeField(auto_now_add=True)
    updated_at=models.DateTimeField(auto_now=True)

    objects = models.Manager()
    qr_code = models.ImageField(upload_to='qr_codes/', null=True, blank=True)

    def save(self, *args, **kwargs):
        if not self.qr_code:
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_L,
                box_size=10,
                border=4,
            )
            qr.add_data(self.numero_matricule)
            qr.make(fit=True)

            img = qr.make_image(fill='black', back_color='white')
            buffer = BytesIO()
            img.save(buffer)
            file_name = f'qr_{self.numero_matricule}.png'
            self.qr_code.save(file_name, File(buffer), save=False)
        super().save(*args, **kwargs)
    
    def calculer_moyenne_par_periode(self, periode):
        notes = Note.objects.filter(eleve=self, trimestre=periode)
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
                eleve=self, 
                periode=periode, 
                defaults={'moyenne': moyenne}
            )
            return moyenne_obj


    def attribuer_rang_par_periode(self, periode):
        moyennes = Moyenne.objects.filter(periode=periode).order_by('-moyenne')
        for index, moyenne in enumerate(moyennes):
            moyenne.rang = index + 1
            moyenne.save()
            
    
    def calculer_moyenne_annuelle(self, annee_scolaire):
        periodes = Periode.objects.filter(annee_scolaire=annee_scolaire)
        moyennes = Moyenne.objects.filter(eleve=self, periode__in=periodes)
        
        if moyennes.exists():
            total_moyennes = sum(moyenne.moyenne for moyenne in moyennes if moyenne.moyenne is not None)
            moyenne_annuelle = total_moyennes / moyennes.count()
            
            # Créer ou mettre à jour la moyenne annuelle
            moyenne_annuelle_obj, created = MoyenneAnnuelle.objects.update_or_create(
                eleve=self, 
                annee_scolaire=annee_scolaire, 
                defaults={'moyenne': moyenne_annuelle}
            )
            return moyenne_annuelle_obj
        
    def attribuer_rang_annuel(self, annee_scolaire):
        moyennes_annuelles = MoyenneAnnuelle.objects.filter(annee_scolaire=annee_scolaire).order_by('-moyenne')
        for index, moyenne_annuelle in enumerate(moyennes_annuelles):
            moyenne_annuelle.rang = index + 1
            moyenne_annuelle.save()


class PromotionHistorique(models.Model):
    """Historique des promotions d'élèves"""
    student = models.ForeignKey('Students', on_delete=models.CASCADE, related_name='promotions')
    ancienne_classe = models.ForeignKey('Classes', on_delete=models.SET_NULL, null=True, related_name='promotions_sortants')
    nouvelle_classe = models.ForeignKey('Classes', on_delete=models.SET_NULL, null=True, related_name='promotions_entrants')
    ancienne_annee = models.ForeignKey('SessionYearModel', on_delete=models.SET_NULL, null=True, related_name='promotions_anciennes')
    nouvelle_annee = models.ForeignKey('SessionYearModel', on_delete=models.SET_NULL, null=True, related_name='promotions_nouvelles')
    date_promotion = models.DateTimeField(auto_now_add=True)
    operation = models.CharField(max_length=50, choices=[
        ('promotion', 'Promotion'),
        ('redoublement', 'Redoublement'),
        ('changement_classe', 'Changement de classe'),
        ('sortie', 'Sortie'),
        ('archivage', 'Archivage')
    ])
    notes_supprimees = models.IntegerField(default=0)
    
    class Meta:
        ordering = ['-date_promotion']
    
    def __str__(self):
        return f"{self.student.admin.first_name} - {self.ancienne_classe} → {self.nouvelle_classe}"

class ArchiveAnnee(models.Model):
    """Archive de fin d'année"""
    annee_scolaire = models.OneToOneField('SessionYearModel', on_delete=models.CASCADE, related_name='archive')
    date_archivage = models.DateTimeField(auto_now_add=True)
    fichier_backup = models.FileField(upload_to='backups/', null=True, blank=True)
    notes_supprimees = models.IntegerField(default=0)
    eleves_promus = models.IntegerField(default=0)
    eleves_redoublants = models.IntegerField(default=0)
    fichier_rapport = models.FileField(upload_to='rapports_promotion/', null=True, blank=True)
    
    def __str__(self):
        return f"Archive {self.annee_scolaire.nom}"



class Attendance(models.Model):
    id=models.AutoField(primary_key=True)
    matiere_id=models.ForeignKey(Matieres,on_delete=models.DO_NOTHING)
    attendance_date=models.DateField()
    created_at=models.DateTimeField(auto_now_add=True)
    session_year_id=models.ForeignKey(SessionYearModel,on_delete=models.CASCADE)
    updated_at=models.DateTimeField(auto_now_add=True)
    objects = models.Manager()

class AttendanceReport(models.Model):
    id=models.AutoField(primary_key=True)
    student_id=models.ForeignKey(Students,on_delete=models.DO_NOTHING)
    attendance_id=models.ForeignKey(Attendance,on_delete=models.CASCADE)
    status=models.BooleanField(default=False)
    created_at=models.DateTimeField(auto_now_add=True)
    updated_at=models.DateTimeField(auto_now_add=True)
    objects=models.Manager()

class LeaveReportStudent(models.Model):
    id=models.AutoField(primary_key=True)
    student_id=models.ForeignKey(Students,on_delete=models.CASCADE)
    leave_date=models.CharField(max_length=255)
    leave_message=models.TextField()
    leave_status=models.IntegerField(default=0)
    created_at=models.DateTimeField(auto_now_add=True)
    updated_at=models.DateTimeField(auto_now_add=True)
    objects=models.Manager()

class LeaveReportProfesseur(models.Model):
    id = models.AutoField(primary_key=True)
    professeur_id = models.ForeignKey(Professeurs, on_delete=models.CASCADE)
    leave_date = models.CharField(max_length=255)
    leave_message = models.TextField()
    leave_status = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now_add=True)
    objects = models.Manager()

class FeedBackStudent(models.Model):
    id = models.AutoField(primary_key=True)
    student_id = models.ForeignKey(Students, on_delete=models.CASCADE)
    feedback = models.TextField()
    feedback_reply = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now_add=True)
    objects = models.Manager()

class FeedBackProfesseurs(models.Model):
    id = models.AutoField(primary_key=True)
    professeur_id = models.ForeignKey(Professeurs, on_delete=models.CASCADE)
    feedback = models.TextField()
    feedback_reply=models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now_add=True)
    objects = models.Manager()

class NotificationStudent(models.Model):
    id = models.AutoField(primary_key=True)
    student_id = models.ForeignKey(Students, on_delete=models.CASCADE)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now_add=True)
    objects = models.Manager()

class NotificationProfesseurs(models.Model):
    id = models.AutoField(primary_key=True)
    professeur_id = models.ForeignKey(Professeurs, on_delete=models.CASCADE)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now_add=True)
    objects = models.Manager()

class StudentResult(models.Model):
    id=models.AutoField(primary_key=True)
    student_id=models.ForeignKey(Students,on_delete=models.CASCADE)
    matiere_id=models.ForeignKey(Matieres,on_delete=models.CASCADE)
    matiere_exam_marks=models.FloatField(default=0)
    matiere_assignment_marks=models.FloatField(default=0)
    created_at=models.DateField(auto_now_add=True)
    updated_at=models.DateField(auto_now_add=True)
    objects=models.Manager()

class OnlineClassRoom(models.Model):
    id=models.AutoField(primary_key=True)
    room_name=models.CharField(max_length=255)
    room_pwd=models.CharField(max_length=255)
    matiere=models.ForeignKey(Matieres,on_delete=models.CASCADE)
    session_years=models.ForeignKey(SessionYearModel,on_delete=models.CASCADE)
    started_by=models.ForeignKey(Professeurs,on_delete=models.CASCADE)
    is_active=models.BooleanField(default=True)
    created_on=models.DateTimeField(auto_now_add=True)
    objects=models.Manager()


class MoyenneCategorie(models.Model):
    eleve = models.ForeignKey('Students', on_delete=models.CASCADE, related_name='moyennes_categorie')
    categorie = models.ForeignKey('CategorieMatiere', on_delete=models.CASCADE, related_name='moyennes')
    periode = models.ForeignKey('Periode', on_delete=models.CASCADE, related_name='moyennes_categorie')
    moyenne = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    rang = models.IntegerField(null=True, blank=True)

    class Meta:
        unique_together = ('eleve', 'categorie', 'periode')

    def __str__(self):
        return f"Moyenne de {self.eleve} pour {self.categorie} en {self.periode}: {self.moyenne}"


class Note(models.Model):
    eleve = models.ForeignKey('Students', on_delete=models.CASCADE, related_name='notes')
    matiere = models.ForeignKey('Matieres', on_delete=models.CASCADE, related_name='notes')
    coefficient = models.DecimalField(max_digits=5, decimal_places=2)
    trimestre = models.ForeignKey('Periode', on_delete=models.CASCADE, related_name='notes')
    evaluation_classe = models.DecimalField(max_digits=5, decimal_places=2, validators=[MaxValueValidator(20)])
    devoir = models.DecimalField(max_digits=5, decimal_places=2, validators=[MaxValueValidator(20)])
    composition = models.DecimalField(max_digits=5, decimal_places=2, validators=[MaxValueValidator(20)])
    moyenne_matiere = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    note_ponderee = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    rang_matiere = models.IntegerField(null=True, blank=True)  # Nouveau champ pour le rang par matière
    numero_matiere = models.IntegerField(null=True, blank=True, default=1)  # Nouveau champ pour le rang par matière
    moyenne_categorie = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now_add=True)
    objects = models.Manager()

    class Meta:
        unique_together = ('eleve', 'matiere', 'trimestre')
        indexes = [
            models.Index(fields=['trimestre', 'eleve'], name='idx_note_trimestre_eleve'),
            models.Index(fields=['trimestre', 'matiere'], name='idx_note_trimestre_matiere'),
            models.Index(fields=['trimestre', 'eleve', 'matiere'], name='idx_note_trimestre_eleve_matiere'),
            
        ]

    def clean(self):
        if self.evaluation_classe > 20 or self.devoir > 20 or self.composition > 20:
            raise ValidationError("La note ne peut pas dépasser 20.")
        elif self.evaluation_classe < 20 or self.devoir < 20 or self.composition < 20:
            raise ValidationError("La note ne peut pas être négative.")
        
        

    def __str__(self):
        eleve_nom = self.eleve.admin.first_name if self.eleve and self.eleve.admin.first_name else "Sans nom d'élève"
        matiere_nom = self.matiere.matiere_name if self.matiere and self.matiere.matiere_name else "Sans nom de matière"
        trimestre_nom = self.trimestre.nom if self.trimestre and self.trimestre.nom else "Sans nom de trimestre"

        return f"{eleve_nom} - {matiere_nom} - {trimestre_nom}"

    class Meta:
        unique_together = ('eleve', 'matiere', 'trimestre')


class ExamenBlanc(models.Model):
    id = models.AutoField(primary_key=True)
    nom = models.CharField(max_length=255)  # BAC1, BAC2, etc.
    classes_concernees = models.ManyToManyField(Classes, related_name='examens_blancs')
    annee_scolaire = models.ForeignKey('SessionYearModel', on_delete=models.CASCADE, related_name='examens_blancs')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    objects = models.Manager()
    
    def assigner_numero_table(self):
        # Récupérer les élèves des classes concernées
        students = Students.objects.filter(classe_id__in=self.classes_concernees.all()).order_by('admin__first_name', 'admin__last_name')
        
        # Assigner un numéro de table
        for i, student in enumerate(students, start=2000):
            NumeroTableExamen.objects.create(
                examen_blanc=self,
                student=student,
                numero_table=i
            )

class NumeroTableExamen(models.Model):
    examen_blanc = models.ForeignKey(ExamenBlanc, on_delete=models.CASCADE, related_name='numero_tables')
    student = models.ForeignKey(Students, on_delete=models.CASCADE, related_name='examens_blancs')
    numero_table = models.IntegerField()
    moyenne = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    rang = models.IntegerField(null=True, blank=True)
    
    class Meta:
        unique_together = ('examen_blanc', 'numero_table')
        ordering = ['numero_table']  # Par ordre croissant des numéros de table


class ExamenNote(models.Model):
    examen = models.ForeignKey('ExamenBlanc', on_delete=models.CASCADE, related_name='examen_notes')
    numero_table_eleve = models.ForeignKey('NumeroTableExamen', on_delete=models.CASCADE, related_name='examen_notes')
    matiere = models.ForeignKey('Matieres', on_delete=models.CASCADE, related_name='examen_notes')
    coefficient = models.DecimalField(max_digits=5, decimal_places=2)
    note = models.DecimalField(max_digits=5, decimal_places=2, validators=[MaxValueValidator(20)])
    rang_matiere = models.IntegerField(null=True, blank=True)  # Nouveau champ pour le rang par matière
    numero_matiere = models.IntegerField(null=True, blank=True, default=1)  # Nouveau champ pour le rang par matière
    moyenne_categorie = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now_add=True)
    objects = models.Manager()
    
    
    def attribuer_rang_matiere(self):
        # Calculer la moyenne si ce n'est pas déjà fait
        self.note
        
        # Récupérer toutes les notes pour la matière et le trimestre actuels
        notes_matiere_examen = ExamenNote.objects.filter(
            matiere=self.matiere, 
            examen=self.examen
        ).order_by('-note')

        
        # Mettre à jour le champ rang_matiere pour chaque note dans l'ordre décroissant de la moyenne de la matière
        for index, note in enumerate(notes_matiere_examen):
            rang_matiere = note.mettre_a_jour_rang_matiere(index + 1)
            self.rang_matiere = rang_matiere
            self.save()
            
    def mettre_a_jour_rang_matiere(self, nouvelle_rang):
        self.rang_matiere = nouvelle_rang
        self.save()


class MoyenneExamen(models.Model):
    examen = models.ForeignKey('ExamenBlanc', on_delete=models.CASCADE, related_name='moyenne_examen')
    numero_table_eleve = models.ForeignKey('NumeroTableExamen', on_delete=models.CASCADE, related_name='moyenne_examen')
    moyenne = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    rang = models.IntegerField(null=True, blank=True)

    def __str__(self):
        return f"Moyenne de {self.numero_table_eleve} pour {self.examen}: {self.moyenne}"
    


class Moyenne(models.Model):
    eleve = models.ForeignKey('Students', on_delete=models.CASCADE, related_name='moyennes')
    periode = models.ForeignKey('Periode', on_delete=models.CASCADE, related_name='moyennes')
    moyenne = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    rang = models.IntegerField(null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=['periode', 'eleve'], name='idx_moyenne_periode_eleve'),
            models.Index(fields=['periode', 'moyenne'], name='idx_moyenne_periode_moyenne'),
        ]

    def __str__(self):
        return f"Moyenne de {self.eleve} pour {self.periode}: {self.moyenne}"


class MoyenneAnnuelle(models.Model):
    eleve = models.ForeignKey('Students', on_delete=models.CASCADE, related_name='moyennes_annuelles')
    annee_scolaire = models.ForeignKey('SessionYearModel', on_delete=models.CASCADE, related_name='moyennes_annuelles')
    moyenne = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    rang = models.IntegerField(null=True, blank=True)

    def __str__(self):
        return f"Moyenne annuelle de {self.eleve} pour {self.annee_scolaire}: {self.moyenne}"


class RangMatiere(models.Model):
    eleve = models.ForeignKey('Students', on_delete=models.CASCADE, related_name='rangs_matiere')
    matiere = models.ForeignKey('Matieres', on_delete=models.CASCADE, related_name='rangs_matiere')
    periode = models.ForeignKey('Periode', on_delete=models.CASCADE, related_name='rangs_matiere')
    rang = models.IntegerField(null=True, blank=True)
    moyenne_matiere = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    
    class Meta:
        unique_together = ('eleve', 'matiere', 'periode')

    def __str__(self):
        return f"Rang de {self.eleve} en {self.matiere} pour {self.periode}: {self.rang}"
    
    

class StatsClasseTrimestre(models.Model):
    classe = models.ForeignKey(
        Classes,
        on_delete=models.CASCADE,
        related_name="stats_trimestre"
    )
    trimestre = models.ForeignKey(
        Periode,
        on_delete=models.CASCADE,
        related_name="stats_classe"
    )

    moyenne_max = models.DecimalField(max_digits=5, decimal_places=2)
    moyenne_min = models.DecimalField(max_digits=5, decimal_places=2)
    moyenne_generale = models.DecimalField(max_digits=5, decimal_places=2)

    class Meta:
        unique_together = ('classe', 'trimestre')
        indexes = [
            models.Index(fields=['classe', 'trimestre']),
        ]

    def __str__(self):
        return f"{self.classe} - {self.trimestre}"



class Bulletin(models.Model):
    eleve = models.ForeignKey('Students', on_delete=models.CASCADE, related_name='bulletins')
    annee_scolaire = models.ForeignKey('SessionYearModel', on_delete=models.CASCADE, related_name='bulletins')
    periode = models.ForeignKey('Periode', on_delete=models.CASCADE, related_name='bulletins', null=True, blank=True)
    moyenne_annuelle = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    rang_annuel = models.IntegerField(null=True, blank=True)
    moyennes_periodes = models.JSONField(default=dict)  # Pour stocker les moyennes par période
    rangs_periodes = models.JSONField(default=dict)  # Pour stocker les rangs par période
    commentaire = models.TextField(null=True, blank=True)  # Optionnel: un champ pour des commentaires

    def __str__(self):
        periode_info = f" pour {self.periode}" if self.periode else ""
        return f"Bulletin de {self.eleve} pour {self.annee_scolaire}{periode_info}"
        
class PaymentCategory(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(null=True, blank=True)

    def __str__(self):
        return self.name

class Payment(models.Model):
    student = models.ForeignKey(Students, on_delete=models.CASCADE, related_name='payments')
    category = models.ForeignKey(PaymentCategory, on_delete=models.CASCADE, related_name='payments')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_date = models.DateField(auto_now_add=True)
    due_date = models.DateField()
    is_paid = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.student.admin.username} - {self.category.name} - {self.amount} CFA"

    class Meta:
        unique_together = ('student', 'category', 'payment_date')


class DisciplineTrimestre(models.Model):
    eleve = models.ForeignKey(Students, on_delete=models.CASCADE)
    trimestre = models.ForeignKey(Periode, on_delete=models.CASCADE)
    annee_scolaire = models.ForeignKey(SessionYearModel, on_delete=models.CASCADE)

    # Tableau d'honneur
    felicitations = models.BooleanField(default=False)
    encouragements = models.BooleanField(default=False)
    tableau_honneur = models.BooleanField(default=False)

    absences = models.IntegerField(default=0)
    retards = models.IntegerField(default=0)

    # Avertissements
    avert_absences = models.BooleanField(default=False)
    avert_retards = models.BooleanField(default=False)
    avert_travail = models.BooleanField(default=False)
    avert_discipline = models.BooleanField(default=False)

    # Blâmes
    blame_travail = models.BooleanField(default=False)
    blame_discipline = models.BooleanField(default=False)

    observation_conseil = models.TextField(blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)



class Comportement(models.Model):
    ASPECT_CHOICES = [
        ('retard', 'Retard'),
        ('absence', 'Absence'),
        ('participation', 'Participation en classe'),
        ('qualite_travail', 'Qualité du travail'),
        ('engagement', 'Engagement'),
        ('proprete', 'Propreté du matériel'),
        ('respect_regles', 'Respect des règles'),
    ]
    aspect = models.CharField(max_length=20, choices=ASPECT_CHOICES)
    points = models.PositiveIntegerField()
    student = models.ForeignKey('Students', on_delete=models.CASCADE, related_name='comportements')
    periode = models.ForeignKey('Periode', on_delete=models.CASCADE, related_name='comportements')
    date = models.DateField()

    def save(self, *args, **kwargs):
        if not self.pk:  # On ne définit les points que lors de la création
            self.points = self.get_points_for_aspect(self.aspect)
        super().save(*args, **kwargs)

    def get_points_for_aspect(self, aspect):
        points_mapping = {
            'retard': 1,
            'absence': 2,
            'participation': 1,
            'qualite_travail': 3,
            'engagement': 2,
            'proprete': 1,
            'respect_regles': 1,
        }
        return points_mapping.get(aspect, 0)  # Retourne 0 si l'aspect n'est pas défini







@receiver(post_save, sender=CustomUser)
def create_user_profile(sender, instance, created, **kwargs):
    if not created:
        return

    if instance.user_type == "1":
        AdminHOD.objects.create(admin=instance)

    elif instance.user_type == "2":
        Professeurs.objects.create(admin=instance, address="")

    elif instance.user_type == "5":
        Secretaire.objects.create(admin=instance, address="")

    elif instance.user_type == "4":
        Economes.objects.create(admin=instance, address="")

    elif instance.user_type == "3":
        default_classe = Classes.objects.first()
        if not default_classe:
            raise ValueError("No classes available.")

        Students.objects.create(
            admin=instance,
            classe_id=default_classe,
            annee_scolaire=SessionYearModel.get_current_session(),
            address="",
            profile_pic="",
            gender="",
            numero_matricule="",
            statut="",
            date_naissance="2000-12-31",
            contact_parent="",
            aptitude_sport=""
        )
