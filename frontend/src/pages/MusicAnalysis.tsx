import { AnalysisWorkbench } from '../components/AnalysisWorkbench';

export default function MusicAnalysis() {
  return (
    <AnalysisWorkbench
      kind="music"
      mediaType="audio"
      title="Music Genre Analysis"
      intro="Upload a song or audio clip and the trained neural network will predict its genre from a spectrogram of the sound. Clips should be at least 3 seconds long."
      analyzeLabel="Analyze music"
      loadingLabel="Analyzing your music…"
      loadingDetail="Decoding the audio, building spectrograms and running the model."
    />
  );
}
