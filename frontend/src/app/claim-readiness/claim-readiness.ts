import { Component, inject, OnInit, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Report } from '../services/report';

type DocumentStatus = 'uploaded' | 'missing' | 'not_verified';

interface DocumentDefinition {
  name: string;
  description: string;
  category: string;
}

interface DocumentCatalogResponse {
  document_catalog: Record<string, DocumentDefinition>;
  claim_types: Record<string, string[]>;
}

interface DocumentInput {
  document_type: string;
  status: DocumentStatus;
  filename?: string;
}

interface ClaimReadinessRequest {
  claim_type: string;
  documents: DocumentInput[];
  additional_required_documents: string[];
}

interface ChecklistItem {
  document_type: string;
  document_name: string;
  category: string;
  description: string;
  status: DocumentStatus;
  filename: string | null;
  message: string;
}

interface ReadinessSummary {
  total_required: number;
  uploaded_count: number;
  missing_count: number;
  not_verified_count: number;
  completion_percentage: number;
}

interface ClaimReadinessResponse {
  claim_type: string;
  readiness_status: string;
  readiness_message: string;
  summary: ReadinessSummary;
  document_checklist: ChecklistItem[];
  missing_documents: ChecklistItem[];
  not_verified_documents: ChecklistItem[];
  next_steps: string[];
  generated_at: string;
  disclaimer: string;
}

interface DocumentRow {
  document_type: string;
  document_name: string;
  description: string;
  category: string;
  status: DocumentStatus;
}

@Component({
  selector: 'app-claim-readiness',
  standalone: true,
  imports: [],
  templateUrl: './claim-readiness.html',
  styleUrl: './claim-readiness.scss'
})
export class ClaimReadiness implements OnInit {

  private readonly http = inject(HttpClient);

  private readonly reportService = inject(Report);

  private readonly apiUrl =
    'http://localhost:8000/claim-readiness';

  claimType = signal('reimbursement');

  claimTypes = [
    { value: 'reimbursement', label: 'Reimbursement Claim' },
    { value: 'cashless', label: 'Cashless Claim' },
    { value: 'claim_review', label: 'Claim Review' }
  ];

  documentCatalog = signal<Record<string, DocumentDefinition>>({});

  claimTypeDocuments = signal<Record<string, string[]>>({});

  documentRows = signal<DocumentRow[]>([]);

  isLoading = signal(false);

  isAnalyzing = signal(false);

  errorMessage = signal('');

  result = signal<ClaimReadinessResponse | null>(null);

  // PDF DOWNLOAD
  isDownloadingReport = signal(false);

  reportError = signal('');

  // =====================================================
  // INITIALIZATION
  // =====================================================

  ngOnInit(): void {
    this.loadDocumentTypes();
  }

  // =====================================================
  // LOAD DOCUMENT TYPES
  // =====================================================

  loadDocumentTypes(): void {

    this.isLoading.set(true);
    this.errorMessage.set('');

    this.http.get<DocumentCatalogResponse>(
      `${this.apiUrl}/document-types`
    ).subscribe({

      next: response => {

        this.documentCatalog.set(response.document_catalog);

        this.claimTypeDocuments.set(response.claim_types);

        this.buildChecklist();

        this.isLoading.set(false);
      },

      error: () => {

        this.errorMessage.set(
          'Unable to load document checklist. Check the backend connection.'
        );

        this.isLoading.set(false);
      }
    });
  }

  // =====================================================
  // CLAIM TYPE SELECTION
  // =====================================================

  onClaimTypeChanged(event: Event): void {

    const select = event.target as HTMLSelectElement;

    this.claimType.set(select.value);

    this.result.set(null);

    this.reportError.set('');

    this.buildChecklist();
  }

  // =====================================================
  // BUILD CHECKLIST
  // =====================================================

  buildChecklist(): void {

    const requiredDocuments =
      this.claimTypeDocuments()[this.claimType()] ?? [];

    const catalog = this.documentCatalog();

    const rows: DocumentRow[] = requiredDocuments.map(
      documentType => {

        const definition = catalog[documentType];

        return {
          document_type: documentType,
          document_name: definition?.name ?? documentType,
          description: definition?.description ?? '',
          category: definition?.category ?? 'Other',
          status: 'not_verified'
        };
      }
    );

    this.documentRows.set(rows);
  }

  // =====================================================
  // UPDATE DOCUMENT STATUS
  // =====================================================

  onDocumentStatusChanged(
    event: Event,
    documentType: string
  ): void {

    const select = event.target as HTMLSelectElement;

    const status = select.value as DocumentStatus;

    if (
      status !== 'uploaded' &&
      status !== 'missing' &&
      status !== 'not_verified'
    ) {
      return;
    }

    this.documentRows.update(rows =>
      rows.map(row =>
        row.document_type === documentType
          ? { ...row, status }
          : row
      )
    );

    // Previous analysis is no longer current.
    this.result.set(null);

    this.reportError.set('');
  }

  // =====================================================
  // ANALYZE CLAIM READINESS
  // =====================================================

  analyzeReadiness(): void {

    if (
      this.isAnalyzing() ||
      this.isLoading() ||
      this.documentRows().length === 0
    ) {
      return;
    }

    const request: ClaimReadinessRequest = {

      claim_type: this.claimType(),

      documents: this.documentRows().map(row => ({
        document_type: row.document_type,
        status: row.status
      })),

      additional_required_documents: []
    };

    this.isAnalyzing.set(true);

    this.errorMessage.set('');

    this.reportError.set('');

    this.result.set(null);

    this.http.post<ClaimReadinessResponse>(
      `${this.apiUrl}/analyze`,
      request
    ).subscribe({

      next: response => {

        this.result.set(response);

        this.isAnalyzing.set(false);
      },

      error: error => {

        this.errorMessage.set(
          typeof error.error?.detail === 'string'
            ? error.error.detail
            : 'Unable to analyze claim readiness.'
        );

        this.isAnalyzing.set(false);
      }
    });
  }

  // =====================================================
  // DOWNLOAD CLAIM READINESS PDF
  // =====================================================

  downloadReadinessReport(): void {

    const analysis = this.result();

    if (!analysis || this.isDownloadingReport()) {
      return;
    }

    this.isDownloadingReport.set(true);

    this.reportError.set('');

    this.reportService.downloadReport(
      'claim_readiness',
      { ...analysis }
    ).subscribe({

      next: () => {

        this.isDownloadingReport.set(false);
      },

      error: () => {

        this.reportError.set(
          'Unable to download the PDF report. Please try again.'
        );

        this.isDownloadingReport.set(false);
      }
    });
  }

  // =====================================================
  // DISPLAY HELPERS
  // =====================================================

  getStatusLabel(status: string): string {

    switch (status) {

      case 'uploaded':
        return 'Uploaded';

      case 'missing':
        return 'Missing';

      case 'not_verified':
        return 'Not Verified';

      default:
        return 'Unknown';
    }
  }

  getReadinessLabel(status: string): string {

    switch (status) {

      case 'documents_missing':
        return 'Documents Missing';

      case 'verification_required':
        return 'Verification Required';

      case 'reported_complete':
        return 'Reported Complete';

      default:
        return 'Unknown';
    }
  }
}