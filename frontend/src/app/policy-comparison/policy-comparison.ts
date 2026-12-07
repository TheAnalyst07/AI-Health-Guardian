import {
  Component,
  inject,
  signal
} from '@angular/core';

import {
  HttpClient,
  HttpErrorResponse
} from '@angular/common/http';


// =====================================================
// TYPES
// =====================================================

type ComparisonStatus =
  | 'matched'
  | 'different'
  | 'not_verified';


interface ComparisonRow {
  field: string;
  label: string;

  policy_a_value: string | null;
  policy_b_value: string | null;

  policy_a_page: number | null;
  policy_b_page: number | null;

  status: ComparisonStatus;
}


interface PolicyComparisonResponse {
  policy_a_filename: string;
  policy_b_filename: string;

  comparisons: ComparisonRow[];

  differences_count: number;
  matches_count: number;
  not_verified_count: number;

  summary: string[];

  generated_at: string;
  disclaimer: string;
}


// =====================================================
// COMPONENT
// =====================================================

@Component({
  selector: 'app-policy-comparison',
  standalone: true,
  imports: [],
  templateUrl: './policy-comparison.html',
  styleUrl: './policy-comparison.scss'
})
export class PolicyComparison {

  private readonly http = inject(HttpClient);

  private readonly apiUrl =
    'http://localhost:8000/policy-comparison';

  private readonly maxFileSize = 10 * 1024 * 1024;


  // =====================================================
  // FILE SELECTION
  // =====================================================

  policyAFile = signal<File | null>(null);
  policyBFile = signal<File | null>(null);


  // =====================================================
  // UI STATE
  // =====================================================

  isComparing = signal(false);

  errorMessage = signal('');
  successMessage = signal('');

  result = signal<PolicyComparisonResponse | null>(null);


  // =====================================================
  // PDF DOWNLOAD STATE
  // =====================================================

  isDownloadingPdf = signal(false);

  downloadError = signal('');
  downloadSuccess = signal('');


  // =====================================================
  // PDF VALIDATION
  // =====================================================

  private isValidPdf(file: File): boolean {

    return (
      file.name.toLowerCase().endsWith('.pdf') &&
      (!file.type || file.type === 'application/pdf') &&
      file.size > 0 &&
      file.size <= this.maxFileSize
    );
  }


  // =====================================================
  // POLICY A FILE SELECTION
  // =====================================================

  onPolicyASelected(event: Event): void {

    if (this.isComparing() || this.isDownloadingPdf()) {
      return;
    }

    const input = event.target as HTMLInputElement;

    const file = input.files?.[0] ?? null;

    this.policyAFile.set(null);

    this.clearResults();

    if (!file) {
      return;
    }

    if (!this.isValidPdf(file)) {

      input.value = '';

      this.errorMessage.set(
        'Policy A must be a valid PDF under 10 MB.'
      );

      return;
    }

    this.policyAFile.set(file);
  }


  // =====================================================
  // POLICY B FILE SELECTION
  // =====================================================

  onPolicyBSelected(event: Event): void {

    if (this.isComparing() || this.isDownloadingPdf()) {
      return;
    }

    const input = event.target as HTMLInputElement;

    const file = input.files?.[0] ?? null;

    this.policyBFile.set(null);

    this.clearResults();

    if (!file) {
      return;
    }

    if (!this.isValidPdf(file)) {

      input.value = '';

      this.errorMessage.set(
        'Policy B must be a valid PDF under 10 MB.'
      );

      return;
    }

    this.policyBFile.set(file);
  }


  // =====================================================
  // CLEAR PREVIOUS RESULTS
  // =====================================================

  clearResults(): void {

    this.result.set(null);

    this.errorMessage.set('');
    this.successMessage.set('');

    this.downloadError.set('');
    this.downloadSuccess.set('');
  }


  // =====================================================
  // CHECK WHETHER COMPARISON CAN RUN
  // =====================================================

  canCompare(): boolean {

    return (
      this.policyAFile() !== null &&
      this.policyBFile() !== null &&
      !this.isComparing() &&
      !this.isDownloadingPdf()
    );
  }


  // =====================================================
  // COMPARE POLICIES
  // =====================================================

  comparePolicies(): void {

    const policyA = this.policyAFile();
    const policyB = this.policyBFile();

    if (
      !policyA ||
      !policyB ||
      this.isComparing() ||
      this.isDownloadingPdf()
    ) {
      return;
    }

    const formData = new FormData();

    formData.append(
      'policy_a_file',
      policyA,
      policyA.name
    );

    formData.append(
      'policy_b_file',
      policyB,
      policyB.name
    );

    this.isComparing.set(true);

    this.clearResults();

    this.http.post<PolicyComparisonResponse>(
      `${this.apiUrl}/compare-pdfs`,
      formData
    ).subscribe({

      next: response => {

        this.result.set(response);

        this.successMessage.set(
          'Insurance policy comparison completed. Review the differences below.'
        );

        this.isComparing.set(false);
      },

      error: (error: HttpErrorResponse) => {

        const detail = error.error?.detail;

        this.errorMessage.set(
          typeof detail === 'string'
            ? detail
            : 'Unable to compare policies. Check both PDFs and the backend connection.'
        );

        this.isComparing.set(false);
      }
    });
  }


  // =====================================================
  // DOWNLOAD COMPARISON PDF
  // =====================================================

  downloadComparisonPdf(): void {

    const comparison = this.result();

    if (
      !comparison ||
      this.isDownloadingPdf() ||
      this.isComparing()
    ) {
      return;
    }

    this.isDownloadingPdf.set(true);

    this.downloadError.set('');
    this.downloadSuccess.set('');

    this.http.post(
      `${this.apiUrl}/download-pdf`,
      comparison,
      {
        responseType: 'blob'
      }
    ).subscribe({

      next: blob => {

        if (
          blob.size === 0 ||
          !blob.type.toLowerCase().includes('pdf')
        ) {

          this.downloadError.set(
            'The server did not return a valid PDF.'
          );

          this.isDownloadingPdf.set(false);

          return;
        }

        const url = URL.createObjectURL(blob);

        const link = document.createElement('a');

        link.href = url;

        link.download =
          'AI_Health_Guardian_Policy_Comparison.pdf';

        document.body.appendChild(link);

        link.click();

        document.body.removeChild(link);

        setTimeout(() => {
          URL.revokeObjectURL(url);
        }, 1000);

        this.downloadSuccess.set(
          'Policy comparison PDF download started.'
        );

        this.isDownloadingPdf.set(false);
      },

      error: (error: HttpErrorResponse) => {

        if (error.status === 0) {

          this.downloadError.set(
            'Cannot connect to the backend. Check that FastAPI is running.'
          );

        } else {

          this.downloadError.set(
            'Unable to generate the policy comparison PDF.'
          );

        }

        this.isDownloadingPdf.set(false);
      }
    });
  }


  // =====================================================
  // STATUS LABEL
  // =====================================================

  getStatusLabel(
    status: ComparisonStatus
  ): string {

    switch (status) {

      case 'matched':
        return 'Matched';

      case 'different':
        return 'Different';

      case 'not_verified':
        return 'Not Verified';

      default:
        return 'Unknown';
    }
  }


  // =====================================================
  // DISPLAY VALUE
  // =====================================================

  displayValue(
    value: string | null
  ): string {

    if (!value || !value.trim()) {
      return 'Not available';
    }

    return value;
  }


  // =====================================================
  // FORMAT SOURCE PAGE
  // =====================================================

  getSourcePage(
    page: number | null
  ): string {

    if (page === null) {
      return 'Source unavailable';
    }

    return `Page ${page}`;
  }


  // =====================================================
  // FORMAT DATE
  // =====================================================

  formatGeneratedDate(
    value: string
  ): string {

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {
      return value;
    }

    return date.toLocaleString('en-IN');
  }
}